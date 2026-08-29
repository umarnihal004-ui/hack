import os

def generate_explanation(evidence):
    """
    Generates a human-readable, explainable forensic summary.
    Includes specific numbered points for detected anomalies and cautious AI warning text.
    """
    api_key = os.environ.get("CLAUDE_API_KEY")
    
    # Generate structured explainable rule-based points first
    rule_explanation = _generate_explainable_points(evidence)
    
    if not api_key or api_key == "your_claude_api_key_here":
        return rule_explanation
        
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        
        prompt = f"""
        You are an expert Document Forensic Analyst. 
        Analyze the following structured evidence and provide a clear 4-bullet executive explanation.
        Use cautious language like 'Potentially AI-generated or digitally manipulated' if anomalies exist.
        
        Evidence:
        - Trust Score: {evidence.get('trust_score')}/100
        - Risk Score: {evidence.get('risk_score')}/100
        - Final Status: {evidence.get('final_status')}
        - Issuer Verification: {evidence.get('issuer_status')}
        - Typography Score: {evidence.get('typography_score')}
        - PDF Forensics Score: {evidence.get('pdf_forensics_score')}
        - Image Forensics Score: {evidence.get('image_forensics_score')}
        - OCR Consistency Score: {evidence.get('ocr_consistency_score')}
        - Template Similarity: {evidence.get('template_similarity_score')}
        - Metadata Analysis: {evidence.get('metadata_score')}
        """
        
        response = client.messages.create(
            model="claude-3-5-sonnet-20240620",
            max_tokens=300,
            temperature=0.2,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text
    except Exception as e:
        print(f"Claude API Error: {e}")
        return rule_explanation

def _generate_explainable_points(evidence):
    status = evidence.get('final_status', 'SUSPICIOUS')
    trust_score = evidence.get('trust_score', 70.0)
    risk_score = evidence.get('risk_score', 30.0)
    
    points = []
    
    # 1. Issuer Check
    issuer_status = evidence.get('issuer_status', 'UNAVAILABLE')
    if issuer_status == 'VERIFIED':
        points.append("Issuer information and QR code data successfully verified against authoritative registry.")
    elif issuer_status == 'MISMATCH':
        points.append("CRITICAL: Extracted document fields mismatch issuer database records.")
    else:
        points.append("Authoritative issuer database verification was unavailable for this document type.")
        
    # 2. Typography
    typo_score = evidence.get('typography_score', 80)
    typo_inconsistencies = evidence.get('font_inconsistencies', [])
    if typo_inconsistencies:
        points.append(f"Typography anomaly: {typo_inconsistencies[0]}.")
    elif typo_score < 75:
        points.append("Register or name number font family differs from surrounding document text.")
    else:
        points.append("Font styles and typography appear uniform across all extracted fields.")
        
    # 3. Image & Noise Forensics
    img_score = evidence.get('image_forensics_score', 80)
    anomalies = evidence.get('image_anomalies', [])
    if anomalies:
        points.append(f"Image anomaly: {anomalies[0]}.")
    elif img_score < 70:
        points.append("Image noise or edge gradient characteristics differ around key text regions.")
    else:
        points.append("Background image noise and pixel edge continuity are consistent.")
        
    # 4. OCR Engines Disagreement
    if evidence.get('ocr_disagreement_detected'):
        points.append("Dual OCR engines (Tesseract & EasyOCR) disagree on key text field extractions.")
    else:
        points.append("Primary and secondary OCR engines yielded consistent text extractions.")
        
    # 5. Metadata / Editing Tools
    meta_software = evidence.get('editing_software_name')
    if meta_software:
        points.append(f"PDF/Image metadata indicates potential editing software ({meta_software}).")
        
    # AI Warning notice if suspicious
    ai_warning = ""
    if status != 'GENUINE' or risk_score > 35.0:
        ai_warning = "\n\nNotice: Document exhibits indicators of being potentially AI-generated or digitally manipulated. Manual forensic review recommended."
        
    summary_text = f"Verification Status: {status} (Trust Score: {trust_score}/100, Risk Score: {risk_score}/100)\n\nKey Observations:\n"
    for idx, p in enumerate(points, 1):
        summary_text += f"{idx}. {p}\n"
        
    return summary_text + ai_warning
