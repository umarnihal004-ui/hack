from backend.database.models import db, Document, VerificationResult, IssuerRecord
from backend.ocr.extract import extract_text_from_image, get_ocr_confidence, extract_fields
from backend.forensic.analyze import detect_blur, mock_error_level_analysis
from backend.verification.qr_check import scan_qr_barcode, verify_against_issuer
from backend.scoring.fusion import calculate_risk_score
from backend.ai.claude import generate_explanation

def run_verification_pipeline(verification_id):
    """
    Executes the multi-layer forensic analysis pipeline.
    Normally run asynchronously (e.g. via Celery), but runs synchronously for MVP.
    """
    # 1. Fetch record
    ver_result = VerificationResult.query.filter_by(verification_id=verification_id).first()
    if not ver_result:
        return
        
    doc = ver_result.document
    image_path = doc.processed_path or doc.original_path
    
    evidence = {}
    
    # 2. Image Quality Gate
    is_blurry, focus = detect_blur(image_path)
    if is_blurry:
        ver_result.system_status = "INSUFFICIENT_QUALITY"
        ver_result.ai_explanation = "The image is too blurry for reliable forensic analysis. Please re-upload a clearer document."
        db.session.commit()
        return
        
    # 3. OCR and Text Extraction
    full_text = extract_text_from_image(image_path)
    ocr_conf = get_ocr_confidence(image_path)
    evidence['ocr_score'] = ocr_conf
    ver_result.ocr_score = ocr_conf
    
    fields = extract_fields(full_text, doc.document_type)
    
    # 4. Image Forensics
    ela_anomaly = mock_error_level_analysis(image_path)
    forensic_score = max(0, 100 - ela_anomaly) # Invert anomaly to score
    evidence['forensic_score'] = forensic_score
    ver_result.forensic_score = forensic_score
    
    # Layout (Mock for MVP)
    evidence['layout_score'] = 90.0
    ver_result.layout_score = 90.0
    
    # 5. QR/Barcode Verification
    qr_data_list = scan_qr_barcode(image_path)
    evidence['qr_status'] = 'UNAVAILABLE'
    evidence['issuer_status'] = 'UNAVAILABLE'
    
    if qr_data_list:
        evidence['qr_status'] = 'DECODED'
        # Assume first QR code is the document ID for this demo
        qr_text = qr_data_list[0]['data']
        
        # 6. Issuer Verification
        all_issuers = IssuerRecord.query.all()
        issuer_status, record = verify_against_issuer([qr_text], all_issuers)
        evidence['issuer_status'] = issuer_status
        
        # Cross check extracted fields (e.g. name)
        if record and record.subject_name:
            if 'name' in fields and record.subject_name.lower() not in fields['name'].lower():
                evidence['issuer_status'] = 'MISMATCH'
                
    ver_result.qr_status = evidence['qr_status']
    ver_result.issuer_status = evidence['issuer_status']
    
    # 7. Evidence Fusion Engine
    final_score, final_status = calculate_risk_score(evidence)
    evidence['final_score'] = final_score
    
    ver_result.overall_risk_score = final_score
    ver_result.system_status = final_status
    
    # 8. Explainable AI
    explanation = generate_explanation(evidence)
    ver_result.ai_explanation = explanation
    
    # Save to DB
    db.session.commit()
    
    return True
