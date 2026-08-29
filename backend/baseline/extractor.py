import os
import cv2
import json
from PIL import Image

def extract_baseline_features(image_path, doc_type="Certificate", issuer_name="NPTEL"):
    """
    Extracts static layout features, perceptual hashes, and variable field positions from a trusted original document.
    """
    if not os.path.exists(image_path):
        return None
        
    try:
        import imagehash
        img = Image.open(image_path).convert('RGB')
        phash_str = str(imagehash.phash(img))
        dhash_str = str(imagehash.dhash(img))
        
        cv_img = cv2.imread(image_path)
        h, w = cv_img.shape[:2] if cv_img is not None else (1000, 800)
        
        static_layout = {
            "dimensions": {"width": w, "height": h},
            "header_region": {"x": 0, "y": 0, "w": w, "h": int(h*0.25)},
            "qr_region": {"x": int(w*0.65), "y": int(h*0.65), "w": int(w*0.3), "h": int(h*0.3)},
            "logo_region": {"x": int(w*0.35), "y": 0, "w": int(w*0.3), "h": int(h*0.2)}
        }
        
        variable_slots = [
            "name", "certificate_number", "register_number", "date", "course", "grade"
        ]
        
        return {
            "template_phash": phash_str,
            "template_dhash": dhash_str,
            "static_layout": static_layout,
            "variable_fields": variable_slots
        }
    except Exception as e:
        print(f"Baseline Extraction Error: {e}")
        return None
