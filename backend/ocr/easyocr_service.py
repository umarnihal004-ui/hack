import os
import cv2
import numpy as np

# Global reader instance cached to avoid reloading model weights on every call
_EASYOCR_READER = None

def extract_text_easyocr(image_path):
    """
    Extracts text using EasyOCR as a secondary OCR engine.
    Returns:
        dict: {
            "text": full_text_string,
            "confidence": avg_confidence,
            "available": bool
        }
    """
    global _EASYOCR_READER
    result = {
        "text": "",
        "confidence": 0.0,
        "available": False
    }
    
    if not os.path.exists(image_path):
        return result

    try:
        import easyocr
        
        if _EASYOCR_READER is None:
            # Initialize reader for English (GPU disabled by default for server stability)
            _EASYOCR_READER = easyocr.Reader(['en'], gpu=False)
            
        # Render PDF first page if image_path is PDF
        working_path = image_path
        ext = os.path.splitext(image_path)[1].lower()
        if ext == '.pdf':
            try:
                import fitz
                doc = fitz.open(image_path)
                if len(doc) > 0:
                    page = doc[0]
                    pix = page.get_pixmap(dpi=150)
                    temp_img = image_path + "_easyocr_tmp.png"
                    pix.save(temp_img)
                    working_path = temp_img
                doc.close()
            except Exception:
                pass
                
        ocr_results = _EASYOCR_READER.readtext(working_path)
        
        extracted_lines = []
        confidences = []
        
        for bbox, text, prob in ocr_results:
            if text and text.strip():
                extracted_lines.append(text.strip())
                confidences.append(float(prob))
                
        full_text = " ".join(extracted_lines)
        avg_conf = (sum(confidences) / len(confidences) * 100.0) if confidences else 0.0
        
        result["text"] = full_text
        result["confidence"] = round(avg_conf, 1)
        result["available"] = True
        
        if working_path != image_path and os.path.exists(working_path):
            try:
                os.remove(working_path)
            except Exception:
                pass
                
        return result

    except ImportError:
        result["text"] = ""
        result["available"] = False
        return result
    except Exception as e:
        print(f"EasyOCR Service Error: {e}")
        result["available"] = False
        return result
