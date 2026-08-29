import os
import re

def analyze_typography(file_path):
    """
    Analyzes document typography and font consistency using PyMuPDF and FontTools.
    Applies conservative rules: multiple fonts on certificates (e.g. titles vs names vs signatures)
    are normal and do NOT constitute forgery.
    """
    result = {
        "status": "NORMAL",
        "typography_score": 100.0,
        "confidence": 0.35,
        "severity": "low",
        "font_inconsistencies": [],
        "suspicious_regions": [],
        "detected_fonts": [],
        "explanation": "Typography appears consistent across document fields."
    }
    
    if not os.path.exists(file_path):
        result["status"] = "UNAVAILABLE"
        result["confidence"] = 0.0
        result["explanation"] = "File not found for typography analysis."
        return result
        
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.pdf':
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(file_path)
            font_families = set()
            font_info_list = []
            suspicious = []
            
            for page in doc:
                blocks = page.get_text("dict")["blocks"]
                for b in blocks:
                    if "lines" in b:
                        for line in b["lines"]:
                            for span in line["spans"]:
                                font_name = span.get("font", "Unknown")
                                text = span.get("text", "").strip()
                                if text:
                                    font_families.add(font_name)
                                    font_info_list.append({
                                        "font_name": font_name,
                                        "text": text,
                                        "bbox": span.get("bbox")
                                    })
                                    
            pdf_fonts = []
            for page in doc:
                pdf_fonts.extend(page.get_fonts())
                
            embedded_fonts = [f[3] for f in pdf_fonts if len(f) > 3]
            result["detected_fonts"] = list(set(embedded_fonts or list(font_families)))
            
            # Check for localized text tampering: font change INSIDE a single continuous text sentence
            for i in range(len(font_info_list) - 1):
                curr = font_info_list[i]
                nxt = font_info_list[i+1]
                if curr["font_name"] != nxt["font_name"]:
                    # Check if next span is a continuation of the same field (e.g. mid-sentence or mid-name)
                    if len(curr["text"]) > 2 and len(nxt["text"]) > 2 and not curr["text"].endswith(':') and not nxt["text"].startswith(':'):
                        if re.search(r'\d{4,}', nxt["text"]) or re.search(r'[A-Z][a-z]+', nxt["text"]):
                            suspicious.append(f"Inline font shift between '{curr['text']}' and '{nxt['text']}'")

            # Multiple fonts on certificates are NORMAL (headings, titles, names, signatures)
            if suspicious:
                result["status"] = "MINOR_VARIATION"
                result["typography_score"] = 80.0
                result["confidence"] = 0.40
                result["severity"] = "low"
                result["font_inconsistencies"] = suspicious
                result["explanation"] = f"Minor typography variation detected: {suspicious[0]}. Insufficient evidence of manipulation."
            else:
                result["status"] = "CONSISTENT"
                result["typography_score"] = 100.0
                result["confidence"] = 0.35
                result["severity"] = "low"
                result["explanation"] = "Typography and font structures are uniform."
                
            doc.close()
            return result
        except Exception as e:
            result["status"] = "UNAVAILABLE"
            result["confidence"] = 0.0
            result["explanation"] = f"PDF typography analysis unavailable: {str(e)}"
            return result
    else:
        # Bitmap images cannot extract TTF streams; mark neutral
        result["status"] = "NEUTRAL"
        result["typography_score"] = 85.0
        result["confidence"] = 0.20
        result["severity"] = "low"
        result["explanation"] = "Bitmap document. Visual font styling evaluated as neutral."
        return result
