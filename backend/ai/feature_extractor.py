import numpy as np

FEATURE_NAMES = [
    "ocr_consistency_score",
    "qr_validity",
    "typography_score",
    "pdf_forensics_score",
    "image_forensics_score",
    "template_similarity_score",
    "metadata_score",
    "issuer_verified",
    "cross_field_match"
]

def extract_forensic_feature_vector(evidence):
    """
    Transforms structured evidence dict into a 1D numerical feature vector for scikit-learn model inference.
    """
    ocr_score = float(evidence.get('ocr_consistency_score', evidence.get('ocr_score', 80.0))) / 100.0
    qr_valid = 1.0 if evidence.get('qr_status') == 'DECODED' else 0.0
    typo_score = float(evidence.get('typography_score', 80.0)) / 100.0
    pdf_score = float(evidence.get('pdf_forensics_score', 80.0)) / 100.0
    img_score = float(evidence.get('image_forensics_score', evidence.get('forensic_score', 80.0))) / 100.0
    tmpl_score = float(evidence.get('template_similarity_score', evidence.get('template_score', 80.0))) / 100.0
    meta_score = float(evidence.get('metadata_score', 80.0)) / 100.0
    
    issuer_status = evidence.get('issuer_status', 'UNAVAILABLE')
    issuer_val = 1.0 if issuer_status == 'VERIFIED' else (-1.0 if issuer_status == 'MISMATCH' else 0.0)
    
    cross_val = 1.0 if issuer_status != 'MISMATCH' and not evidence.get('ocr_disagreement_detected', False) else 0.0
    
    vec = np.array([
        ocr_score,
        qr_valid,
        typo_score,
        pdf_score,
        img_score,
        tmpl_score,
        meta_score,
        issuer_val,
        cross_val
    ], dtype=np.float32)
    
    return vec
