import pytesseract
import cv2
import re

def extract_text_from_image(image_path):
    """
    Extracts text from the preprocessed image using Tesseract OCR.
    Returns the full text string.
    """
    try:
        # Pytesseract expects an image. If it's a PDF, we'd normally convert it first.
        # Assuming image_path is an image for this MVP.
        img = cv2.imread(image_path)
        if img is None:
            return ""
            
        # Optional: custom config
        custom_config = r'--oem 3 --psm 6'
        text = pytesseract.image_to_string(img, config=custom_config)
        return text.strip()
    except Exception as e:
        print(f"OCR Error: {e}")
        return ""

def get_ocr_confidence(image_path):
    """
    Get average OCR confidence score (0-100)
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            return 0.0
            
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        confidences = [int(c) for c in data['conf'] if int(c) != -1]
        if not confidences:
            return 0.0
        return sum(confidences) / len(confidences)
    except Exception as e:
        print(f"OCR Confidence Error: {e}")
        return 0.0

def extract_fields(text, doc_type):
    """
    Heuristic extraction of key fields based on document type.
    """
    fields = {}
    lines = text.lower().split('\n')
    
    if doc_type == "Degree Certificate":
        for line in lines:
            if "name" in line and ":" in line:
                fields['name'] = line.split(":", 1)[1].strip().title()
            if "degree" in line or "bachelor" in line or "master" in line:
                fields['degree'] = line.title()
                
    elif doc_type == "Invoice":
        for line in lines:
            if "total" in line and "$" in line:
                fields['total'] = line.strip()
                
    return fields
