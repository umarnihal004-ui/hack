import cv2
import numpy as np
import os
from PIL import Image, ImageChops, ImageEnhance

def detect_blur(image_path, threshold=100.0):
    """
    Detect blur using variance of the Laplacian.
    Returns (is_blurry, focus_measure)
    """
    try:
        image = cv2.imread(image_path)
        if image is None:
            return False, 0.0
            
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        focus_measure = cv2.Laplacian(gray, cv2.CV_64F).var()
        return focus_measure < threshold, focus_measure
    except Exception as e:
        print(f"Blur detection error: {e}")
        return False, 0.0

def real_error_level_analysis(image_path):
    """
    Calculates JPEG Error Level Analysis (ELA) re-compression metrics.
    No mock or random heuristics.
    """
    try:
        temp_jpg = image_path + "_ela_temp.jpg"
        original = Image.open(image_path).convert('RGB')
        original.save(temp_jpg, 'JPEG', quality=95)
        
        compressed = Image.open(temp_jpg).convert('RGB')
        diff = ImageChops.difference(original, compressed)
        
        extrema = diff.getextrema()
        max_diff = max([ex[1] for ex in extrema])
        scale = 255.0 / max_diff if max_diff != 0 else 1.0
        diff_enhanced = ImageEnhance.Brightness(diff).enhance(scale)
        
        diff_arr = np.array(diff_enhanced, dtype=np.float32)
        ela_val = float(np.mean(diff_arr))
        
        if os.path.exists(temp_jpg):
            os.remove(temp_jpg)
            
        return ela_val
    except Exception:
        return 0.0

def detect_document_validity(image_path, text_content="", qr_present=False):
    """
    Classifies whether the input image is a valid document (PDF, Certificate, Invoice, ID card, Form)
    or a non-document image (e.g., photo of a carrot, animal, nature, random object).
    Returns (is_document, reason)
    """
    try:
        ext = os.path.splitext(image_path)[1].lower()
        
        # 1. PDF documents with valid pages are always documents
        if ext == '.pdf':
            try:
                import fitz
                doc = fitz.open(image_path)
                if len(doc) > 0:
                    doc.close()
                    return True, "PDF Document"
                doc.close()
            except Exception:
                pass

        # 2. Presence of valid QR / Barcode
        if qr_present:
            return True, "Contains QR/Barcode Document Marker"

        # 3. Clean and check extracted OCR text
        clean_text = "".join(c for c in text_content if c.isalnum())
        if len(clean_text) >= 6:
            return True, f"Legible document text detected ({len(clean_text)} characters)"

        # 4. Vision inspection: Detect text-like horizontal contours / edges
        img = cv2.imread(image_path)
        if img is None:
            return False, "Unreadable image file"

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 3))
        grad = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, kernel)
        _, thresh = cv2.threshold(grad, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)

        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        text_line_contours = 0
        for c in contours:
            x, y, cw, ch = cv2.boundingRect(c)
            aspect_ratio = cw / float(ch + 1e-5)
            if aspect_ratio > 1.8 and cw > 20 and 6 < ch < (h / 3):
                text_line_contours += 1

        if text_line_contours >= 4 or len(clean_text) >= 8:
            return True, f"Document layout and text lines detected ({text_line_contours} text lines)"

        return False, "No document text or layout markers detected. Image appears to be an object, photo, or non-document file."

    except Exception as e:
        print(f"Document classification error: {e}")
        return True, "Default classification"
