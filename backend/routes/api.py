import os
import uuid
import hashlib
import json
from werkzeug.utils import secure_filename
from flask import Blueprint, request, jsonify, current_app
from backend.database.models import db, Document, VerificationResult
from backend.forensic.preprocess import preprocess_image
from datetime import datetime

api_bp = Blueprint('api', __name__)

ALLOWED_MIME_TYPES = {
    'image/png', 'image/jpeg', 'image/jpg', 'image/webp', 'application/pdf'
}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

def generate_file_hash(filepath):
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as afile:
        buf = afile.read()
        hasher.update(buf)
    return hasher.hexdigest()

def validate_upload_security(file):
    """
    Validates file extension, size, and corruption integrity.
    """
    if not file or file.filename == '':
        return False, 'No file selected'
        
    filename = secure_filename(file.filename)
    if not allowed_file(filename):
        return False, f'File extension not allowed. Supported formats: {", ".join(current_app.config["ALLOWED_EXTENSIONS"])}'
        
    return True, None

@api_bp.route('/upload', methods=['POST'])
def upload_document():
    if 'document' not in request.files:
        return jsonify({'error': 'No document file part in request'}), 400
        
    file = request.files['document']
    is_valid, err_msg = validate_upload_security(file)
    if not is_valid:
        return jsonify({'error': err_msg}), 400

    reanalyze = request.form.get('reanalyze', '').lower() in ['true', '1', 'yes']
        
    try:
        filename = secure_filename(file.filename)
        ext = filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}.{ext}"
        
        original_path = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(original_path)
        
        # Check for corruption / unreadability
        file_size = os.path.getsize(original_path)
        if file_size == 0:
            if os.path.exists(original_path): os.remove(original_path)
            return jsonify({'error': 'Uploaded file is empty (0 bytes)'}), 400
            
        if ext in ['png', 'jpg', 'jpeg', 'webp']:
            try:
                from PIL import Image
                with Image.open(original_path) as img:
                    img.verify()
            except Exception:
                if os.path.exists(original_path): os.remove(original_path)
                return jsonify({'error': 'Corrupted or unreadable image file'}), 400
        elif ext == 'pdf':
            try:
                import fitz
                doc = fitz.open(original_path)
                if len(doc) == 0:
                    doc.close()
                    if os.path.exists(original_path): os.remove(original_path)
                    return jsonify({'error': 'Corrupted or empty PDF file'}), 400
                doc.close()
            except Exception:
                if os.path.exists(original_path): os.remove(original_path)
                return jsonify({'error': 'Corrupted or encrypted PDF file'}), 400
                
        # Generate exact file SHA-256 hash
        doc_hash = generate_file_hash(original_path)
        
        # --- PRE-INSERT DUPLICATE HASH CHECK ---
        existing_doc = Document.query.filter_by(document_hash=doc_hash).first()
        
        if existing_doc:
            # File is an exact duplicate of a previously uploaded document
            # Clean up the newly uploaded temp file since existing_doc is already stored
            if os.path.exists(original_path):
                try:
                    os.remove(original_path)
                except Exception:
                    pass

            if not reanalyze:
                # Find the most recent verification result for this document
                existing_ver = VerificationResult.query.filter_by(document_id=existing_doc.id)\
                                                      .order_by(VerificationResult.created_at.desc())\
                                                      .first()
                
                result_url = f"/result/{existing_ver.verification_id}" if existing_ver else "/dashboard"
                
                return jsonify({
                    "status": "duplicate",
                    "message": "This document has already been analyzed.",
                    "document_id": existing_doc.id,
                    "document_hash": existing_doc.document_hash,
                    "verification_id": existing_ver.verification_id if existing_ver else None,
                    "previous_status": existing_ver.system_status if existing_ver else "UNKNOWN",
                    "trust_score": existing_ver.trust_score if existing_ver else 0.0,
                    "risk_score": existing_ver.overall_risk_score if existing_ver else 0.0,
                    "previous_analysis_time": existing_doc.upload_time.isoformat() if existing_doc.upload_time else None,
                    "result_url": result_url
                }), 409

            else:
                # User selected "Analyze Again" -> Create a new VerificationResult linked to existing_doc
                ver_id = f"DV-{datetime.utcnow().strftime('%Y')}-{uuid.uuid4().hex[:6].upper()}"
                new_ver = VerificationResult(
                    verification_id=ver_id,
                    document_id=existing_doc.id,
                    system_status="PROCESSING"
                )
                db.session.add(new_ver)
                db.session.commit()
                
                # Execute pipeline for re-analysis
                from backend.services.pipeline import run_verification_pipeline
                run_verification_pipeline(ver_id)
                
                return jsonify({
                    "status": "success",
                    "message": "Document re-analyzed successfully",
                    "document_id": existing_doc.id,
                    "verification_id": ver_id,
                    "document_type": existing_doc.document_type,
                    "is_reanalysis": True,
                    "result_url": f"/result/{ver_id}"
                }), 200

        # --- NEW UNIQUE DOCUMENT WORKFLOW ---
        # Preprocessing
        processed_filename = f"proc_{unique_filename}"
        processed_path = os.path.join(current_app.config['PROCESSED_FOLDER'], processed_filename)
        final_processed_path = preprocess_image(original_path, processed_path)
        
        doc_type = request.form.get('document_type')
        if not doc_type:
            lname = filename.lower()
            if 'cert' in lname or 'degree' in lname: doc_type = "Degree Certificate"
            elif 'inv' in lname or 'bill' in lname: doc_type = "Invoice"
            elif 'id' in lname or 'pass' in lname: doc_type = "Identity Document"
            else: doc_type = "Standard Document"
            
        new_doc = Document(
            filename=filename,
            original_path=original_path,
            processed_path=final_processed_path,
            mime_type=file.mimetype,
            file_size=file_size,
            document_type=doc_type,
            document_hash=doc_hash
        )
        db.session.add(new_doc)
        db.session.commit()
        
        ver_id = f"DV-{datetime.utcnow().strftime('%Y')}-{uuid.uuid4().hex[:6].upper()}"
        new_ver = VerificationResult(
            verification_id=ver_id,
            document_id=new_doc.id,
            system_status="PROCESSING"
        )
        db.session.add(new_ver)
        db.session.commit()
        
        # Trigger pipeline
        from backend.services.pipeline import run_verification_pipeline
        run_verification_pipeline(ver_id)
        
        return jsonify({
            'status': 'success',
            'message': 'File uploaded and analyzed successfully',
            'document_id': new_doc.id,
            'verification_id': ver_id,
            'document_type': doc_type,
            'result_url': f"/result/{ver_id}"
        }), 200

    except Exception as e:
        print(f"Backend Upload API Exception: {e}")
        return jsonify({'error': 'An internal database error occurred while processing the document upload.'}), 500

@api_bp.route('/verification/<ver_id>', methods=['GET'])
def get_verification(ver_id):
    ver = VerificationResult.query.filter_by(verification_id=ver_id).first()
    if not ver:
        return jsonify({'error': 'Verification record not found'}), 404
        
    evidence = json.loads(ver.evidence_json) if ver.evidence_json else {}
    
    return jsonify({
        'verification_id': ver.verification_id,
        'status': ver.system_status,
        'trust_score': ver.trust_score if ver.trust_score is not None else 0.0,
        'risk_score': ver.overall_risk_score if ver.overall_risk_score is not None else 100.0,
        'ocr_score': ver.ocr_score,
        'typography_score': ver.typography_score,
        'pdf_score': ver.pdf_score,
        'forensic_score': ver.forensic_score,
        'template_score': ver.template_score,
        'metadata_score': ver.metadata_score,
        'issuer_status': ver.issuer_status,
        'qr_status': ver.qr_status,
        'ai_explanation': ver.ai_explanation,
        'evidence': evidence,
        'created_at': ver.created_at.isoformat() if ver.created_at else None
    })
