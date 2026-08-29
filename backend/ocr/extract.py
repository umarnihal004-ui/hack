import pytesseract
import cv2
import re
import os
from difflib import SequenceMatcher
from backend.ocr.easyocr_service import extract_text_easyocr

def extract_text_from_image(image_path):
    """
    Extracts text from the document image using Tesseract OCR.
    Handles PDF rendering if input is a PDF.
    """
    try:
        working_path = image_path
        ext = os.path.splitext(image_path)[1].lower()
        if ext == '.pdf':
            try:
                import fitz
                doc = fitz.open(image_path)
                if len(doc) > 0:
                    page = doc[0]
                    pix = page.get_pixmap(dpi=150)
                    temp_img = image_path + "_tess_tmp.png"
                    pix.save(temp_img)
                    working_path = temp_img
                doc.close()
            except Exception:
                pass

        img = cv2.imread(working_path)
        if img is None:
            return ""
            
        custom_config = r'--oem 3 --psm 6'
        text = pytesseract.image_to_string(img, config=custom_config)
        
        if working_path != image_path and os.path.exists(working_path):
            try:
                os.remove(working_path)
            except Exception:
                pass

        return text.strip()
    except Exception as e:
        print(f"Tesseract OCR Error: {e}")
        return ""

def get_ocr_confidence(image_path):
    """
    Get average OCR confidence score (0-100) using Tesseract.
    """
    try:
        working_path = image_path
        ext = os.path.splitext(image_path)[1].lower()
        if ext == '.pdf':
            try:
                import fitz
                doc = fitz.open(image_path)
                if len(doc) > 0:
                    page = doc[0]
                    pix = page.get_pixmap(dpi=150)
                    temp_img = image_path + "_tess_conf.png"
                    pix.save(temp_img)
                    working_path = temp_img
                doc.close()
            except Exception:
                pass

        img = cv2.imread(working_path)
        if img is None:
            return 0.0
            
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        confidences = [int(c) for c in data['conf'] if int(c) != -1]
        
        if working_path != image_path and os.path.exists(working_path):
            try:
                os.remove(working_path)
            except Exception:
                pass

        if not confidences:
            return 0.0
        return sum(confidences) / len(confidences)
    except Exception as e:
        print(f"OCR Confidence Error: {e}")
        return 0.0

def run_dual_ocr_verification(image_path, doc_type=None):
    """
    Dual OCR Verification: Runs Tesseract and EasyOCR engines and compares extracted key fields.
    Returns:
        dict: {
            "tesseract_text": ...,
            "easyocr_text": ...,
            "tesseract_confidence": ...,
            "easyocr_confidence": ...,
            "ocr_consistency_score": ...,
            "ocr_disagreement_detected": bool,
            "disagreements": [],
            "extracted_fields": {}
        }
    """
    tess_text = extract_text_from_image(image_path)
    tess_conf = get_ocr_confidence(image_path)
    
    easyocr_res = extract_text_easyocr(image_path)
    easy_text = easyocr_res.get("text", "")
    easy_conf = easyocr_res.get("confidence", 0.0)
    
    tess_fields = extract_fields(tess_text, doc_type)
    easy_fields = extract_fields(easy_text, doc_type)
    
    disagreements = []
    ocr_disagreement = False
    
    # Compare common key fields if both extracted
    all_keys = set(tess_fields.keys()).union(set(easy_fields.keys()))
    combined_fields = {}
    
    for key in all_keys:
        t_val = tess_fields.get(key, "")
        e_val = easy_fields.get(key, "")
        
        combined_fields[key] = t_val or e_val
        
        if t_val and e_val:
            similarity = SequenceMatcher(None, t_val.lower(), e_val.lower()).ratio()
            if similarity < 0.70:
                ocr_disagreement = True
                disagreements.append({
                    "field": key,
                    "tesseract_value": t_val,
                    "easyocr_value": e_val,
                    "similarity": round(similarity, 2)
                })
                
    # Calculate OCR consistency score
    if tess_text and easy_text:
        text_similarity = SequenceMatcher(None, tess_text.lower(), easy_text.lower()).ratio()
        base_score = text_similarity * 100.0
    else:
        base_score = max(tess_conf, easy_conf, 70.0)
        
    if ocr_disagreement:
        base_score -= 15.0
        
    ocr_consistency_score = float(round(max(30.0, min(100.0, base_score)), 1))
    
    return {
        "tesseract_text": tess_text,
        "easyocr_text": easy_text,
        "tesseract_confidence": round(tess_conf, 1),
        "easyocr_confidence": round(easy_conf, 1),
        "easyocr_available": easyocr_res.get("available", False),
        "ocr_consistency_score": ocr_consistency_score,
        "ocr_disagreement_detected": ocr_disagreement,
        "disagreements": disagreements,
        "extracted_fields": combined_fields
    }

def extract_fields(text, doc_type):
    """
    Heuristic extraction of key fields based on document text & document type.
    Extracts: Name, Register Number, Certificate Number, Date, Institution, Course, Grade/Marks.
    """
    fields = {}
    lines = text.split('\n')
    full_lower = text.lower()
    
    for line in lines:
        line_clean = line.strip()
        line_lower = line_clean.lower()
        
        # Name
        if ("name" in line_lower or "student" in line_lower or "candidate" in line_lower) and ":" in line_clean:
            fields['name'] = line_clean.split(":", 1)[1].strip()
            
        # Register / Roll Number
        elif re.search(r'(register|reg|roll|registration|id)\s*(no|num|number)?\s*[:#-]?\s*([a-z0-9]+)', line_lower):
            match = re.search(r'(register|reg|roll|registration|id)\s*(no|num|number)?\s*[:#-]?\s*([a-z0-9]+)', line_lower)
            if match:
                fields['register_number'] = match.group(3).upper()
                
        # Certificate Number
        elif re.search(r'(certificate|cert|serial)\s*(no|num|number)?\s*[:#-]?\s*([a-z0-9]+)', line_lower):
            match = re.search(r'(certificate|cert|serial)\s*(no|num|number)?\s*[:#-]?\s*([a-z0-9]+)', line_lower)
            if match:
                fields['certificate_number'] = match.group(3).upper()
                
        # Date
        elif ("date" in line_lower or "issued" in line_lower) and re.search(r'\d{1,4}[-/\.]\d{1,2}[-/\.]\d{1,4}', line_clean):
            match = re.search(r'\d{1,4}[-/\.]\d{1,2}[-/\.]\d{1,4}', line_clean)
            if match:
                fields['date'] = match.group(0)
                
        # Course / Degree
        elif "degree" in line_lower or "bachelor" in line_lower or "master" in line_lower or "course" in line_lower:
            fields['course'] = line_clean.title()
            
        # Grade / Marks / CGPA
        elif "cgpa" in line_lower or "grade" in line_lower or "marks" in line_lower:
            fields['grade'] = line_clean
            
    return fields
