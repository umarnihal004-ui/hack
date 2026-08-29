"""
Central Evidence Fusion & Forensic Scoring Configuration.
Configures reliability weights, evidence categorization rules, and status thresholds.
"""

RELIABILITY_WEIGHTS = {
    'issuer_verification': 1.00,
    'digital_signature': 1.00,
    'qr_issuer_match': 0.95,
    'qr_ocr_match': 0.90,
    'cross_field_consistency': 0.90,
    'ocr_consistency': 0.80,
    'strong_tamper_localization': 0.85,
    'template_similarity': 0.50,
    'image_forensic_anomaly': 0.45,
    'typography': 0.35,
    'metadata': 0.20,
    'compression_noise': 0.15
}

# Categorization maps
STRONG_POSITIVE_SIGNALS = {
    'ISSUER_VERIFIED',
    'QR_VERIFIED',
    'QR_OCR_MATCH',
    'DIGITAL_SIGNATURE_VALID',
    'CERTIFICATE_ID_VERIFIED',
    'CROSS_FIELD_MATCH'
}

STRONG_NEGATIVE_SIGNALS = {
    'ISSUER_MISMATCH',
    'QR_OCR_MISMATCH',
    'DIGITAL_SIGNATURE_INVALID',
    'CERTIFICATE_ID_NOT_FOUND',
    'LOCALIZED_TAMPER_DETECTED'
}

WEAK_ANOMALY_SIGNALS = {
    'TYPOGRAPHY_VARIATION',
    'METADATA_ANOMALY',
    'JPEG_COMPRESSION',
    'NOISE_VARIANCE',
    'TEMPLATE_SIMILARITY_LOW',
    'OCR_UNCERTAINTY'
}

NEUTRAL_UNAVAILABLE_SIGNALS = {
    'QR_NOT_FOUND',
    'QR_UNAVAILABLE',
    'ISSUER_UNAVAILABLE',
    'METADATA_UNAVAILABLE',
    'TYPOGRAPHY_UNAVAILABLE',
    'TEMPLATE_UNAVAILABLE',
    'SIGNATURE_UNAVAILABLE'
}

# Status Taxonomy
STATUS_VERIFIED = "VERIFIED"
STATUS_VERIFIED_MINOR = "VERIFIED_WITH_MINOR_ANOMALIES"
STATUS_SUSPICIOUS = "SUSPICIOUS"
STATUS_HIGH_RISK = "HIGH_RISK"
STATUS_UNABLE_TO_VERIFY = "UNABLE_TO_VERIFY"
STATUS_NOT_DOCUMENT = "NOT_A_DOCUMENT"
