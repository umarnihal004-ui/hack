import os
import uuid
import hashlib
from werkzeug.utils import secure_filename
from flask import Blueprint, request, jsonify, current_app
from backend.database.models import db, Document, VerificationResult
from backend.forensic.preprocess import preprocess_image
from datetime import datetime

api_bp = Blueprint('api', __name__)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

def generate_file_hash(filepath):
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as afile:
        buf = afile.read()
        hasher.update(buf)
    return hasher.hexdigest()

@api_bp.route('/upload', methods=['POST'])
def upload_document():
    if 'document' not in request.files:
        return jsonify({'error': 'No file part'}), 400
        
    file = request.files['document']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Create unique filename
        ext = filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}.{ext}"
        
        original_path = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(original_path)
        
        # Basic Validation & Info Extraction
        file_size = os.path.getsize(original_path)
        doc_hash = generate_file_hash(original_path)
        
        # Preprocessing
        processed_filename = f"proc_{unique_filename}"
        processed_path = os.path.join(current_app.config['PROCESSED_FOLDER'], processed_filename)
        
        # If it's a PDF, preprocess_image will just return original_path for now
        final_processed_path = preprocess_image(original_path, processed_path)
        
        # Simple heuristic classification based on filename (mock)
        doc_type = "Unknown"
        lname = filename.lower()
        if 'cert' in lname or 'degree' in lname: doc_type = "Degree Certificate"
        elif 'inv' in lname or 'bill' in lname: doc_type = "Invoice"
        elif 'id' in lname or 'pass' in lname: doc_type = "Identity Document"
        
        # Save to DB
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
        
        # Create initial verification record
        ver_id = f"DV-{datetime.utcnow().strftime('%Y')}-{uuid.uuid4().hex[:6].upper()}"
        new_ver = VerificationResult(
            verification_id=ver_id,
            document_id=new_doc.id,
            system_status="PROCESSING"
        )
        db.session.add(new_ver)
        db.session.commit()
        
        # Trigger Pipeline (Synchronous for MVP demo)
        from backend.services.pipeline import run_verification_pipeline
        run_verification_pipeline(ver_id)
        
        return jsonify({
            'message': 'File uploaded and processed successfully',
            'document_id': new_doc.id,
            'verification_id': ver_id,
            'document_type': doc_type
        }), 200
        
    return jsonify({'error': 'File type not allowed'}), 400

@api_bp.route('/verification/<ver_id>', methods=['GET'])
def get_verification(ver_id):
    ver = VerificationResult.query.filter_by(verification_id=ver_id).first()
    if not ver:
        return jsonify({'error': 'Not found'}), 404
        
    return jsonify({
        'verification_id': ver.verification_id,
        'status': ver.system_status,
        'risk_score': ver.overall_risk_score,
        'ocr_score': ver.ocr_score,
        'forensic_score': ver.forensic_score,
        'issuer_status': ver.issuer_status,
        'ai_explanation': ver.ai_explanation
    })

