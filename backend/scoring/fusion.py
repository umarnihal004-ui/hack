def calculate_risk_score(evidence):
    """
    Evidence Fusion Engine:
    Combines various forensic signals to generate a final risk score (0-100).
    Higher score = more authentic / lower risk.
    """
    
    # Base weights (can be calibrated)
    weights = {
        'ocr': 0.15,
        'layout': 0.15,
        'forensic': 0.20,
        'issuer': 0.40,
        'metadata': 0.10
    }
    
    score = 0.0
    
    # Forensic metrics
    ocr_score = evidence.get('ocr_score', 50)
    layout_score = evidence.get('layout_score', 50)
    forensic_score = evidence.get('forensic_score', 50) # Inverted from anomaly score
    metadata_score = evidence.get('metadata_score', 50)
    
    score += (ocr_score * weights['ocr'])
    score += (layout_score * weights['layout'])
    score += (forensic_score * weights['forensic'])
    score += (metadata_score * weights['metadata'])
    
    # Issuer metrics (heavy weight)
    issuer_status = evidence.get('issuer_status', 'UNAVAILABLE')
    
    if issuer_status == 'VERIFIED':
        score += (100 * weights['issuer'])
    elif issuer_status == 'MISMATCH':
        # Massive penalty for data mismatch
        score -= 30
    elif issuer_status == 'NOT_FOUND':
        # Moderate penalty
        score -= 10
    else:
        # Unavailable, assume neutral (50)
        score += (50 * weights['issuer'])
        
    # Clamp score to 0-100
    final_score = max(0, min(100, score))
    
    # Determine Status
    status = "MANUAL_REVIEW"
    if final_score >= 85 and issuer_status == 'VERIFIED':
        status = "VERIFIED"
    elif final_score >= 70:
        if issuer_status == 'UNAVAILABLE':
            status = "VISUALLY_CONSISTENT"
        else:
            status = "LOW_RISK"
    elif final_score < 40 or issuer_status == 'MISMATCH':
        status = "HIGH_RISK"
        
    return final_score, status
