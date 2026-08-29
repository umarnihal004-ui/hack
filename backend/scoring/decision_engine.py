from backend.scoring.config import (
    RELIABILITY_WEIGHTS,
    STATUS_VERIFIED,
    STATUS_VERIFIED_MINOR,
    STATUS_SUSPICIOUS,
    STATUS_HIGH_RISK,
    STATUS_UNABLE_TO_VERIFY,
    STATUS_NOT_DOCUMENT
)

def evaluate_final_decision(evidence):
    """
    Central Decision Engine for DocVerify Universal.
    Outputs the single authoritative result object:
    {
        "status": str,
        "trust_score": float,
        "risk_score": float,
        "strong_positive_evidence": list,
        "strong_negative_evidence": list,
        "weak_evidence": list,
        "unavailable_evidence": list,
        "decision_reason": str,
        "explanation": str
    }
    Enforces risk_score = 100.0 - trust_score mathematically.
    Separates AUTHENTICITY EVIDENCE from FORENSIC ANOMALY EVIDENCE.
    """
    if evidence.get('is_document') == False:
        return {
            "status": STATUS_NOT_DOCUMENT,
            "trust_score": 0.0,
            "risk_score": 100.0,
            "strong_positive_evidence": [],
            "strong_negative_evidence": [{"signal": "NOT_A_DOCUMENT", "reason": "No document text or layout markers detected."}],
            "weak_evidence": [],
            "unavailable_evidence": [],
            "decision_reason": "Upload rejected: Image does not appear to be a document.",
            "explanation": "Classification Result: NOT A VALID DOCUMENT\n\nReason: Uploaded file does not contain document text, official seals, or certificate layout markers (e.g. photo of an object/food like a carrot). Please upload a valid document."
        }

    strong_positive = []
    strong_negative = []
    weak_evidence = []
    unavailable_evidence = []

    # 1. Authenticity Evidence: QR & Issuer Verification
    qr_res = evidence.get('qr_details', {})
    qr_status = qr_res.get('qr_status', 'QR_NOT_FOUND')
    issuer_status = qr_res.get('issuer_status', 'ISSUER_UNAVAILABLE')
    qr_ocr_match = qr_res.get('qr_ocr_match')

    if issuer_status == 'ISSUER_VERIFIED' or qr_status == 'QR_VERIFIED':
        strong_positive.append({
            "signal": "ISSUER_VERIFIED",
            "score": 100.0,
            "confidence": qr_res.get('confidence', 0.95),
            "weight": RELIABILITY_WEIGHTS['issuer_verification'],
            "reason": qr_res.get('explanation', 'Authoritative registry verified document identity.')
        })
    elif issuer_status == 'ISSUER_MISMATCH':
        strong_negative.append({
            "signal": "ISSUER_MISMATCH",
            "score": 0.0,
            "confidence": 0.95,
            "weight": RELIABILITY_WEIGHTS['issuer_verification'],
            "reason": qr_res.get('explanation', 'CRITICAL: Extracted fields mismatch issuer database records.')
        })
    else:
        unavailable_evidence.append({
            "signal": "ISSUER_UNAVAILABLE",
            "reason": "Authoritative issuer database API was offline or unavailable for this document type."
        })

    if qr_ocr_match is True:
        strong_positive.append({
            "signal": "QR_OCR_MATCH",
            "score": 100.0,
            "confidence": 0.90,
            "weight": RELIABILITY_WEIGHTS['qr_ocr_match'],
            "reason": "QR payload matches OCR extracted Certificate ID & Name."
        })
    elif qr_ocr_match is False and qr_status != 'QR_NOT_FOUND':
        strong_negative.append({
            "signal": "QR_OCR_MISMATCH",
            "score": 0.0,
            "confidence": 0.90,
            "weight": RELIABILITY_WEIGHTS['qr_ocr_match'],
            "reason": "CRITICAL: Visible Certificate ID / Name conflicts with QR payload."
        })
    elif qr_status == 'QR_NOT_FOUND':
        unavailable_evidence.append({
            "signal": "QR_UNAVAILABLE",
            "reason": "QR/Barcode payload absent or unreadable. Neutral signal."
        })

    # 2. Baseline Comparison Evidence
    base_res = evidence.get('baseline_details', {})
    if base_res.get('baseline_matched'):
        if issuer_status == 'ISSUER_MISMATCH' or qr_ocr_match is False:
            strong_negative.append({
                "signal": "BASELINE_FIELD_TAMPER",
                "score": 0.0,
                "confidence": 0.90,
                "weight": RELIABILITY_WEIGHTS['strong_tamper_localization'],
                "reason": "CRITICAL: Document layout matches trusted baseline, but variable field content conflicts with QR/Issuer records."
            })
        else:
            strong_positive.append({
                "signal": "BASELINE_MATCHED",
                "score": float(base_res.get('similarity_score', 95.0)),
                "confidence": 0.90,
                "weight": RELIABILITY_WEIGHTS['template_similarity'],
                "reason": base_res.get('explanation', 'Document matches trusted original baseline layout.')
            })
    elif base_res.get('static_layout_mismatch'):
        strong_negative.append({
            "signal": "BASELINE_LAYOUT_ALTERED",
            "score": 20.0,
            "confidence": 0.85,
            "weight": RELIABILITY_WEIGHTS['strong_tamper_localization'],
            "reason": base_res.get('explanation', 'Static layout features diverge from registered trusted original.')
        })

    # 3. Dual OCR Consistency Evidence
    ocr_res = evidence.get('ocr_details', {})
    if ocr_res.get('ocr_disagreement_detected'):
        weak_evidence.append({
            "signal": "OCR_DISAGREEMENT",
            "score": float(ocr_res.get('ocr_consistency_score', 75.0)),
            "confidence": 0.50,
            "weight": RELIABILITY_WEIGHTS['ocr_consistency'],
            "reason": "Dual OCR engines disagree on minor characters (likely low resolution or decorative font)."
        })
    elif ocr_res.get('tesseract_text'):
        strong_positive.append({
            "signal": "OCR_CONSISTENT",
            "score": 100.0,
            "confidence": 0.80,
            "weight": RELIABILITY_WEIGHTS['ocr_consistency'],
            "reason": "Primary and secondary OCR engines yielded consistent text extractions."
        })

    # 4. Typography Forensics Evidence
    typo_res = evidence.get('typography_details', {})
    if typo_res.get('status') == 'UNAVAILABLE':
        unavailable_evidence.append({"signal": "TYPOGRAPHY_UNAVAILABLE", "reason": typo_res.get('explanation')})
    elif typo_res.get('status') == 'MINOR_VARIATION':
        weak_evidence.append({
            "signal": "TYPOGRAPHY_VARIATION",
            "score": float(typo_res.get('typography_score', 80.0)),
            "confidence": typo_res.get('confidence', 0.35),
            "weight": RELIABILITY_WEIGHTS['typography'],
            "reason": typo_res.get('explanation', 'Minor font variation detected.')
        })

    # 5. Advanced Image Forensics & Localized Tamper Evidence
    img_res = evidence.get('image_details', {})
    if img_res.get('status') == 'UNAVAILABLE':
        unavailable_evidence.append({"signal": "IMAGE_FORENSICS_UNAVAILABLE", "reason": img_res.get('explanation')})
    elif img_res.get('localized_tamper_detected'):
        strong_negative.append({
            "signal": "LOCALIZED_TAMPER_DETECTED",
            "score": 20.0,
            "confidence": img_res.get('confidence', 0.85),
            "weight": RELIABILITY_WEIGHTS['strong_tamper_localization'],
            "reason": img_res.get('explanation', 'Localized compression boundary anomaly detected around key text fields.')
        })
    elif img_res.get('status') == 'MINOR_COMPRESSION_VARIATION':
        weak_evidence.append({
            "signal": "JPEG_COMPRESSION_NOISE",
            "score": float(img_res.get('image_forensics_score', 85.0)),
            "confidence": img_res.get('confidence', 0.30),
            "weight": RELIABILITY_WEIGHTS['compression_noise'],
            "reason": "Normal JPEG/scan noise variation."
        })

    # 6. Metadata Forensics Evidence
    meta_res = evidence.get('metadata_details', {})
    if meta_res.get('status') == 'UNAVAILABLE':
        unavailable_evidence.append({"signal": "METADATA_UNAVAILABLE", "reason": "EXIF/PDF metadata absent or stripped."})
    elif meta_res.get('editing_software_detected'):
        weak_evidence.append({
            "signal": "METADATA_SOFTWARE_NOTE",
            "score": 85.0,
            "confidence": 0.20,
            "weight": RELIABILITY_WEIGHTS['metadata'],
            "reason": meta_res.get('explanation', 'Authoring software note in metadata.')
        })

    # --- WEIGHTED TRUST SCORE CALCULATION ---
    total_pos_points = 0.0
    total_pos_weights = 0.0
    
    for item in strong_positive:
        w = item['confidence'] * item['weight']
        total_pos_points += item['score'] * w
        total_pos_weights += w
        
    for item in weak_evidence:
        w = item['confidence'] * item['weight']
        total_pos_points += item['score'] * w
        total_pos_weights += w
        
    if total_pos_weights > 0:
        base_trust = total_pos_points / total_pos_weights
    else:
        base_trust = 75.0 # Neutral baseline if only unavailable signals exist

    negative_penalty = 0.0
    for neg in strong_negative:
        negative_penalty += 50.0 * neg['confidence'] * neg['weight']
        
    trust_score = max(0.0, min(100.0, base_trust - negative_penalty))
    risk_score = round(100.0 - trust_score, 1)
    trust_score = round(trust_score, 1)

    # --- DECISION GATE ENGINE ---
    # Rule 1: STRONG NEGATIVE EVIDENCE -> HIGH_RISK
    if strong_negative:
        status = STATUS_HIGH_RISK
        decision_reason = "Rule 1: High Risk triggered by strong negative evidence (Issuer mismatch / QR payload conflict / Localized tamper)."
        trust_score = min(40.0, trust_score)
        risk_score = round(100.0 - trust_score, 1)

    # Rule 2: STRONG POSITIVE AUTHENTICITY EVIDENCE PRESENT
    elif any(p['signal'] in ['ISSUER_VERIFIED', 'QR_OCR_MATCH', 'BASELINE_MATCHED'] for p in strong_positive):
        if weak_evidence:
            status = STATUS_VERIFIED_MINOR
            decision_reason = "Rule 2A: Authenticity supported by strong positive verification; minor low-severity observations noted."
        else:
            status = STATUS_VERIFIED
            decision_reason = "Rule 2B: Authenticity fully verified by authoritative issuer / QR match."
        trust_score = max(88.0, trust_score)
        risk_score = round(100.0 - trust_score, 1)

    # Rule 3: NO STRONG POSITIVE AUTHENTICITY EVIDENCE (Issuer unavailable, QR absent, Baseline missing)
    # A document WITHOUT authenticity evidence MUST NOT BE VERIFIED!
    else:
        if weak_evidence and trust_score < 70.0:
            status = STATUS_SUSPICIOUS
            decision_reason = "Rule 3A: External issuer verification unavailable and visual anomalies detected."
        else:
            status = STATUS_UNABLE_TO_VERIFY
            decision_reason = "Rule 3B: External issuer registry verification unavailable. Document layout is consistent, but authenticity cannot be guaranteed without external verification."
        trust_score = min(78.0, max(50.0, trust_score))
        risk_score = round(100.0 - trust_score, 1)

    # Build human-readable explanation
    explanation_text = f"Verification Status: {status} (Trust Score: {trust_score}/100, Risk Score: {risk_score}/100)\n\nKey Observations:\n"
    obs_idx = 1
    if strong_positive:
        for p in strong_positive:
            explanation_text += f"{obs_idx}. [STRONG POSITIVE] {p['reason']}\n"
            obs_idx += 1
    if strong_negative:
        for n in strong_negative:
            explanation_text += f"{obs_idx}. [STRONG NEGATIVE] {n['reason']}\n"
            obs_idx += 1
    if weak_evidence:
        for w in weak_evidence:
            explanation_text += f"{obs_idx}. [MINOR NOTE] {w['reason']}\n"
            obs_idx += 1
    if unavailable_evidence:
        for u in unavailable_evidence:
            explanation_text += f"{obs_idx}. [NEUTRAL] {u['reason']}\n"
            obs_idx += 1

    return {
        "status": status,
        "trust_score": trust_score,
        "risk_score": risk_score,
        "strong_positive_evidence": strong_positive,
        "strong_negative_evidence": strong_negative,
        "weak_evidence": weak_evidence,
        "unavailable_evidence": unavailable_evidence,
        "decision_reason": decision_reason,
        "explanation": explanation_text
    }
