import json
from backend.database.models import db, Document, VerificationResult, IssuerRecord
from backend.forensic.analyze import detect_blur, detect_document_validity
from backend.ocr.extract import run_dual_ocr_verification
from backend.forensic.typography import analyze_typography
from backend.forensic.pdf_forensics import analyze_pdf_structure
from backend.forensic.image_analysis import analyze_advanced_image_forensics
from backend.forensic.template_matching import compare_with_template
from backend.forensic.metadata import analyze_metadata
from backend.verification.qr_check import verify_qr_and_issuer
from backend.baseline.comparator import compare_document_with_baselines
from backend.scoring.decision_engine import evaluate_final_decision
from backend.ai.predictor import get_ml_authenticity_score

def run_verification_pipeline(verification_id):
    """
    Executes the multi-layer document forensics verification pipeline.
    Runs all forensic layers, baseline comparison, and passes evidence to central Decision Engine.
    Transitions state machine to COMPLETED upon execution.
    """
    # 1. Fetch record
    ver_result = VerificationResult.query.filter_by(verification_id=verification_id).first()
    if not ver_result:
        return False
        
    doc = ver_result.document
    file_path = doc.processed_path or doc.original_path
    
    evidence = {}
    
    # State: VALIDATING
    ver_result.system_status = "VALIDATING"
    db.session.commit()
    
    # 2. Image Quality Gate
    is_blurry, focus = detect_blur(file_path)
    evidence['quality_focus_measure'] = focus
    if is_blurry:
        ver_result.system_status = "INSUFFICIENT_QUALITY"
        ver_result.ai_explanation = "The uploaded document is too blurry for reliable forensic analysis. Please re-upload a higher resolution copy."
        db.session.commit()
        return True

    # State: ANALYZING
    ver_result.system_status = "ANALYZING"
    db.session.commit()

    # 3. Dual OCR Verification (Tesseract + EasyOCR)
    ocr_res = run_dual_ocr_verification(file_path, doc.document_type)
    evidence['ocr_consistency_score'] = ocr_res.get('ocr_consistency_score', 80.0)
    evidence['ocr_score'] = ocr_res.get('ocr_consistency_score', 80.0)
    evidence['ocr_disagreement_detected'] = ocr_res.get('ocr_disagreement_detected', False)
    evidence['ocr_details'] = ocr_res
    extracted_fields = ocr_res.get('extracted_fields', {})
    tess_text = ocr_res.get('tesseract_text', '')
    easy_text = ocr_res.get('easyocr_text', '')
    combined_text = f"{tess_text} {easy_text}".strip()

    # 4. Multi-Pass QR Code & Barcode Verification
    all_issuers = IssuerRecord.query.all()
    qr_res = verify_qr_and_issuer(file_path, extracted_fields, all_issuers)
    evidence['qr_status'] = qr_res.get('qr_status', 'QR_NOT_FOUND')
    evidence['issuer_status'] = qr_res.get('issuer_status', 'ISSUER_UNAVAILABLE')
    evidence['qr_details'] = qr_res

    # 5. Document vs Non-Document Gate
    is_doc, doc_reason = detect_document_validity(file_path, combined_text, qr_res.get('qr_status') != 'QR_NOT_FOUND')
    evidence['is_document'] = is_doc
    if not is_doc:
        ver_result.system_status = "NOT_A_DOCUMENT"
        ver_result.trust_score = 0.0
        ver_result.overall_risk_score = 100.0
        ver_result.ocr_score = 0.0
        ver_result.forensic_score = 0.0
        ver_result.typography_score = 0.0
        ver_result.pdf_score = 0.0
        ver_result.template_score = 0.0
        ver_result.metadata_score = 0.0
        ver_result.issuer_status = "UNAVAILABLE"
        ver_result.qr_status = "UNAVAILABLE"
        ver_result.ai_explanation = f"Classification Result: NOT A VALID DOCUMENT\n\nReason: {doc_reason}\n\nNotice: Uploaded file does not contain document text, official seals, or certificate layout markers (e.g. photo of an object/food like a carrot). Please upload a valid document."
        ver_result.evidence_json = json.dumps({"is_document": False, "reason": doc_reason})
        db.session.commit()
        return True

    # 6. Trusted Baseline Comparison
    base_res = compare_document_with_baselines(file_path, doc.document_type)
    evidence['baseline_details'] = base_res

    # 7. Typography / Font Forensics
    typo_res = analyze_typography(file_path)
    evidence['typography_score'] = typo_res.get('typography_score', 80.0)
    evidence['font_inconsistencies'] = typo_res.get('font_inconsistencies', [])
    evidence['typography_details'] = typo_res
    
    # 8. PDF Forensics
    pdf_res = analyze_pdf_structure(file_path)
    evidence['pdf_forensics_score'] = pdf_res.get('pdf_forensics_score', 80.0)
    evidence['pdf_details'] = pdf_res
    
    # 9. Advanced Image Forensics
    img_res = analyze_advanced_image_forensics(file_path)
    evidence['image_forensics_score'] = img_res.get('image_forensics_score', 80.0)
    evidence['forensic_score'] = img_res.get('image_forensics_score', 80.0)
    evidence['image_anomalies'] = img_res.get('anomalies', [])
    evidence['image_details'] = img_res
    
    # 10. ImageHash Template Matching
    tmpl_res = compare_with_template(file_path, doc_type=doc.document_type)
    evidence['template_similarity_score'] = tmpl_res.get('template_similarity_score', 85.0)
    evidence['template_score'] = tmpl_res.get('template_similarity_score', 85.0)
    evidence['template_details'] = tmpl_res
    
    # 11. Metadata Forensics
    meta_res = analyze_metadata(file_path)
    evidence['metadata_score'] = meta_res.get('metadata_score', 80.0)
    evidence['editing_software_name'] = meta_res.get('editing_software_name')
    evidence['metadata_details'] = meta_res

    # State: FUSING_EVIDENCE
    ver_result.system_status = "FUSING_EVIDENCE"
    db.session.commit()

    # 12. ML Model Inference
    ml_res = get_ml_authenticity_score(evidence)
    evidence['ml_details'] = ml_res
    
    # 13. Central Decision Engine Evaluation
    decision_result = evaluate_final_decision(evidence)
    
    trust_score = decision_result["trust_score"]
    risk_score = decision_result["risk_score"]
    final_status = decision_result["status"]
    explanation = decision_result["explanation"]
    
    evidence['trust_score'] = trust_score
    evidence['risk_score'] = risk_score
    evidence['final_status'] = final_status
    evidence['decision_details'] = decision_result
    
    # Update DB fields with authoritative Decision Engine output
    ver_result.trust_score = trust_score
    ver_result.overall_risk_score = risk_score
    ver_result.system_status = final_status # COMPLETED with authoritative classification
    ver_result.ocr_score = evidence['ocr_score']
    ver_result.layout_score = evidence['template_score']
    ver_result.forensic_score = evidence['forensic_score']
    ver_result.typography_score = evidence['typography_score']
    ver_result.pdf_score = evidence['pdf_forensics_score']
    ver_result.template_score = evidence['template_score']
    ver_result.metadata_score = evidence['metadata_score']
    ver_result.qr_status = evidence['qr_status']
    ver_result.issuer_status = evidence['issuer_status']
    ver_result.ai_explanation = explanation
    ver_result.evidence_json = json.dumps(evidence)
    
    # Commit DB transaction
    db.session.commit()
    return True
