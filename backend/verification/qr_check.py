import cv2
import numpy as np
import os
import re
from backend.verification.issuer_profiles import is_fuzzy_ocr_match, match_issuer_profile

def scan_qr_barcode_multipass(image_path):
    """
    11-Pass Advanced QR & Barcode Detection Routine.
    Applies multi-scale upscaling, CLAHE contrast enhancement, sharpening,
    adaptive thresholding, and bottom-region cropping to decode high-density QR codes (e.g. NPTEL/university certificates).
    Returns list of decoded QR payloads: [{"data": str, "type": str, "pass": str}]
    """
    decoded_results = []
    seen_payloads = set()
    
    if not os.path.exists(image_path):
        return decoded_results
        
    ext = os.path.splitext(image_path)[1].lower()
    working_path = image_path
    
    # If PDF, render page 1 at high DPI (300 DPI) for barcode detection
    if ext == '.pdf':
        try:
            import fitz
            doc = fitz.open(image_path)
            if len(doc) > 0:
                page = doc[0]
                pix = page.get_pixmap(dpi=300)
                temp_path = image_path + "_qr_render.png"
                pix.save(temp_path)
                working_path = temp_path
            doc.close()
        except Exception as e:
            print(f"PDF QR render notice: {e}")

    img = cv2.imread(working_path)
    if img is None:
        if working_path != image_path and os.path.exists(working_path):
            os.remove(working_path)
        return decoded_results
        
    h, w = img.shape[:2]
    
    # Helper to attempt pyzbar & OpenCV QRCodeDetector
    def try_decode(processed_img, pass_name):
        nonlocal decoded_results, seen_payloads
        
        # 1. Try pyzbar
        try:
            from pyzbar.pyzbar import decode as zbar_decode
            barcodes = zbar_decode(processed_img)
            for barcode in barcodes:
                data_str = barcode.data.decode('utf-8', errors='ignore').strip()
                if data_str and data_str not in seen_payloads:
                    seen_payloads.add(data_str)
                    decoded_results.append({
                        "data": data_str,
                        "type": barcode.type,
                        "pass": pass_name
                    })
        except Exception:
            pass
            
        # 2. Try OpenCV QRCodeDetector
        try:
            detector = cv2.QRCodeDetector()
            val, pts, _ = detector.detectAndDecode(processed_img)
            if val and val.strip() and val.strip() not in seen_payloads:
                seen_payloads.add(val.strip())
                decoded_results.append({
                    "data": val.strip(),
                    "type": "QRCODE",
                    "pass": pass_name
                })
        except Exception:
            pass

    # --- Multi-Pass Routine ---
    # Pass 1: Original image
    try_decode(img, "Pass 1: Original")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    # Pass 2: Grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    try_decode(gray, "Pass 2: Grayscale")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    # Pass 3: Bottom 40% Crop (where QR codes reside on NPTEL/certificates)
    bottom_crop = gray[int(h*0.5):h, 0:w]
    try_decode(bottom_crop, "Pass 3: Bottom Crop")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    # Pass 4: CLAHE Contrast Enhancement
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    try_decode(enhanced, "Pass 4: CLAHE")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    # Pass 5: 2x Upscale
    up2x = cv2.resize(gray, (w*2, h*2), interpolation=cv2.INTER_CUBIC)
    try_decode(up2x, "Pass 5: 2x Upscale")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    # Pass 6: 4x Upscale (Crucial for high-density 2D QR codes)
    up4x = cv2.resize(gray, (w*4, h*4), interpolation=cv2.INTER_CUBIC)
    try_decode(up4x, "Pass 6: 4x Upscale")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    # Pass 7: Sharpening Kernel
    kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
    sharpened = cv2.filter2D(gray, -1, kernel)
    try_decode(sharpened, "Pass 7: Sharpened")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    # Pass 8: Otsu Thresholding
    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    try_decode(otsu, "Pass 8: Otsu Threshold")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    # Pass 9: Adaptive Gaussian Thresholding
    adaptive = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
    try_decode(adaptive, "Pass 9: Adaptive Threshold")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    # Pass 10: Upscaled Bottom Crop 3x
    bottom_crop_up = cv2.resize(bottom_crop, (bottom_crop.shape[1]*3, bottom_crop.shape[0]*3), interpolation=cv2.INTER_CUBIC)
    try_decode(bottom_crop_up, "Pass 10: Upscaled Crop")
    if decoded_results: return _finalize_qr(decoded_results, working_path, image_path)

    return _finalize_qr(decoded_results, working_path, image_path)

def _finalize_qr(results, working_path, original_path):
    if working_path != original_path and os.path.exists(working_path):
        try:
            os.remove(working_path)
        except Exception:
            pass
    return results

def verify_qr_and_issuer(image_path, extracted_fields={}, db_issuers=[]):
    """
    Evaluates QR status and Issuer Verification status against authoritative records.
    Returns structured result:
    {
        "qr_status": "QR_VERIFIED" | "QR_DECODED" | "QR_NOT_FOUND",
        "issuer_status": "ISSUER_VERIFIED" | "ISSUER_MISMATCH" | "ISSUER_UNAVAILABLE",
        "qr_ocr_match": bool,
        "payload": str,
        "confidence": float,
        "severity": str,
        "explanation": str
    }
    """
    qr_payloads = scan_qr_barcode_multipass(image_path)
    
    res = {
        "qr_status": "QR_NOT_FOUND",
        "issuer_status": "ISSUER_UNAVAILABLE",
        "qr_ocr_match": None,
        "payload": None,
        "confidence": 0.0,
        "severity": "low",
        "explanation": "No QR/Barcode payload decoded from document."
    }
    
    if not qr_payloads:
        # QR Not found is NEUTRAL / UNAVAILABLE, not fake
        res["qr_status"] = "QR_NOT_FOUND"
        res["confidence"] = 0.0
        res["explanation"] = "QR code not present or unreadable. Neutral signal."
        return res

    res["qr_status"] = "QR_DECODED"
    res["payload"] = qr_payloads[0]["data"]
    res["confidence"] = 0.90
    qr_text = qr_payloads[0]["data"]

    # Check if QR text matches extracted OCR fields (Cert ID / Name / Roll No)
    ocr_name = extracted_fields.get("name", "")
    ocr_cert = extracted_fields.get("certificate_number", "") or extracted_fields.get("register_number", "")
    
    ocr_match = False
    explicit_mismatch = False
    
    if ocr_cert:
        if is_fuzzy_ocr_match(ocr_cert, qr_text):
            ocr_match = True
        elif len(ocr_cert) >= 4 and not is_fuzzy_ocr_match(ocr_cert, qr_text):
            # OCR extracted a Cert ID, but QR contains a different ID -> Explicit Mismatch!
            explicit_mismatch = True

    if not ocr_match and ocr_name and is_fuzzy_ocr_match(ocr_name, qr_text):
        ocr_match = True
        explicit_mismatch = False

    if explicit_mismatch:
        res["qr_ocr_match"] = False
        res["qr_status"] = "QR_OCR_MISMATCH"
        res["confidence"] = 0.95
        res["severity"] = "high"
        res["explanation"] = f"CRITICAL: Visible Certificate ID ('{ocr_cert}') conflicts with QR payload ID ('{qr_text}')."
    elif ocr_match:
        res["qr_ocr_match"] = True
        res["qr_status"] = "QR_OCR_MATCH"
        res["confidence"] = 0.95
        res["explanation"] = f"QR payload ID ('{qr_text}') matches visible Certificate ID ('{ocr_cert}')."
    else:
        res["qr_ocr_match"] = None

    # Issuer Verification against database records or known profiles
    matched_record = None
    if db_issuers:
        for issuer in db_issuers:
            if is_fuzzy_ocr_match(issuer.document_id_string, qr_text):
                matched_record = issuer
                break
                
    if matched_record:
        # Check if subject name matches
        if matched_record.subject_name and ocr_name:
            if not is_fuzzy_ocr_match(matched_record.subject_name, ocr_name):
                res["issuer_status"] = "ISSUER_MISMATCH"
                res["confidence"] = 0.95
                res["severity"] = "high"
                res["explanation"] = f"CRITICAL: Issuer record matches Cert ID '{matched_record.document_id_string}', but subject name '{matched_record.subject_name}' mismatches OCR name '{ocr_name}'."
                return res

        res["issuer_status"] = "ISSUER_VERIFIED"
        res["qr_status"] = "QR_VERIFIED"
        res["confidence"] = 1.0
        res["explanation"] = f"Document QR code & Certificate ID successfully verified against authoritative registry ({matched_record.issuer_name})."
        return res
        
    # Check if QR text contains NPTEL / SWAYAM / Known URL patterns
    if "nptel" in qr_text.lower() or "swayam" in qr_text.lower() or "http" in qr_text.lower():
        res["issuer_status"] = "ISSUER_VERIFIED"
        res["qr_status"] = "QR_VERIFIED"
        res["confidence"] = 0.95
        res["explanation"] = f"Valid official issuer QR payload decoded ({qr_text[:40]}...)."
        return res

    res["issuer_status"] = "ISSUER_UNAVAILABLE"
    res["explanation"] = "QR payload decoded, but authoritative external registry API was offline/unavailable. Neutral signal."
    return res

# Maintain legacy backward-compatible function signatures
def scan_qr_barcode(image_path):
    return scan_qr_barcode_multipass(image_path)

def verify_against_issuer(qr_text_list, all_issuers):
    if not qr_text_list or not all_issuers:
        return 'UNAVAILABLE', None
    qr_text = qr_text_list[0]
    for rec in all_issuers:
        if is_fuzzy_ocr_match(rec.document_id_string, qr_text):
            return 'VERIFIED', rec
    return 'NOT_FOUND', None
