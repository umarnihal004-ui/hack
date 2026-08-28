import os
import anthropic

def generate_explanation(evidence):
    """
    Generates a human-readable explanation of the forensic findings using Claude API.
    Does NOT send the image, only the structured evidence object.
    """
    api_key = os.environ.get("CLAUDE_API_KEY")
    
    # If no API key or in Demo Mode without key, return mock explanation
    if not api_key or api_key == "your_claude_api_key_here":
        return _generate_mock_explanation(evidence)
        
    try:
        client = anthropic.Anthropic(api_key=api_key)
        
        prompt = f"""
        You are an expert Document Forensic Analyst. 
        Analyze the following structured evidence from a document verification system and provide a concise, 
        human-readable executive summary (max 4 sentences) explaining the risk and whether human review is needed.
        
        Evidence:
        - OCR Confidence: {evidence.get('ocr_score')}/100
        - Image Forensic Score (authenticity): {evidence.get('forensic_score')}/100
        - Issuer Verification: {evidence.get('issuer_status')}
        - QR/Barcode Data: {evidence.get('qr_status')}
        - Final Risk Score: {evidence.get('final_score')}/100 (Higher is safer)
        
        Provide only the summary. Do not make definitive legal claims. Use professional, cautious language.
        """
        
        response = client.messages.create(
            model="claude-3-5-sonnet-20240620",
            max_tokens=200,
            temperature=0.2,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        return response.content[0].text
    except Exception as e:
        print(f"Claude API Error: {e}")
        return "AI explanation temporarily unavailable due to API error."

def _generate_mock_explanation(evidence):
    # Fallback explanation logic based on evidence
    issuer = evidence.get('issuer_status', 'UNAVAILABLE')
    score = evidence.get('final_score', 0)
    
    if issuer == 'MISMATCH':
        return "The document shows a critical mismatch with issuer records. The QR code or document ID does not match the expected metadata. Immediate manual review is required."
    elif score >= 85 and issuer == 'VERIFIED':
        return "The document demonstrates strong structural integrity and high OCR confidence. It has been successfully verified against the authoritative issuer database. Low risk of manipulation detected."
    elif score >= 70:
        return "The document appears visually consistent with expected templates and shows no obvious signs of image manipulation. However, authoritative issuer verification is unavailable, so authenticity cannot be fully guaranteed."
    else:
        return "Multiple forensic anomalies were detected, including potential image manipulation or low OCR quality. Manual review is highly recommended to inspect highlighted regions."
