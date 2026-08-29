import os
import cv2
from PIL import Image

def compare_with_template(file_path, template_folder=None, doc_type=None):
    """
    Compares submitted document against trusted document templates using ImageHash.
    Applies conservative rules: template divergence is a low-severity indicator (confidence = 0.50).
    If template is missing/unavailable, returns status = "UNAVAILABLE", confidence = 0.0.
    """
    result = {
        "status": "UNAVAILABLE",
        "template_similarity": 1.0,
        "template_match": True,
        "template_similarity_score": 85.0,
        "confidence": 0.0,
        "severity": "low",
        "hash_distance": 0,
        "template_found": False,
        "explanation": "No registered template files available for direct structural comparison."
    }
    
    if not os.path.exists(file_path):
        result["explanation"] = "Document file not found for template comparison."
        return result

    try:
        import imagehash
        
        working_path = file_path
        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.pdf':
            try:
                import fitz
                doc = fitz.open(file_path)
                if len(doc) > 0:
                    page = doc[0]
                    pix = page.get_pixmap(dpi=150)
                    temp_path = file_path + "_tmpl_render.png"
                    pix.save(temp_path)
                    working_path = temp_path
                doc.close()
            except Exception:
                pass

        sub_img = Image.open(working_path).convert('RGB')
        sub_phash = imagehash.phash(sub_img)
        
        if not template_folder:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            template_folder = os.path.join(base_dir, 'instance', 'templates')
            
        template_files = []
        if os.path.exists(template_folder):
            for fname in os.listdir(template_folder):
                if fname.lower().endswith(('.png', '.jpg', '.jpeg', '.pdf')):
                    template_files.append(os.path.join(template_folder, fname))
                    
        if not template_files:
            if working_path != file_path and os.path.exists(working_path):
                os.remove(working_path)
            return result # Unavailable / neutral
            
        best_similarity = 0.0
        best_distance = 64
        matched_template_name = None
        
        for tmpl_path in template_files:
            try:
                tmpl_img = Image.open(tmpl_path).convert('RGB')
                tmpl_phash = imagehash.phash(tmpl_img)
                dist = sub_phash - tmpl_phash
                sim = max(0.0, (64.0 - dist) / 64.0)
                if sim > best_similarity:
                    best_similarity = sim
                    best_distance = dist
                    matched_template_name = os.path.basename(tmpl_path)
            except Exception:
                continue
                
        result["template_found"] = True
        result["template_similarity"] = round(best_similarity, 3)
        result["hash_distance"] = int(best_distance)
        result["template_match"] = best_similarity >= 0.75
        result["template_similarity_score"] = float(round(best_similarity * 100.0, 1))
        
        if result["template_match"]:
            result["status"] = "MATCHED"
            result["confidence"] = 0.50
            result["severity"] = "low"
            result["explanation"] = f"Layout matches template '{matched_template_name}' ({round(best_similarity * 100, 1)}% structural similarity)."
        else:
            result["status"] = "LAYOUT_DIVERGENCE"
            result["confidence"] = 0.40
            result["severity"] = "low"
            result["explanation"] = f"Layout diverges from template '{matched_template_name}'. Minor low-severity signal."
            
        if working_path != file_path and os.path.exists(working_path):
            try:
                os.remove(working_path)
            except Exception:
                pass
                
        return result

    except Exception as e:
        result["explanation"] = f"Template matching notice: {str(e)}"
        return result
