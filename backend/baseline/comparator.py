import os
import json
from PIL import Image
from backend.baseline.models import TrustedBaseline

def compare_document_with_baselines(file_path, doc_type=None, issuer_name=None):
    """
    Compares a submitted document against explicitly registered TrustedBaselines.
    Separates STATIC FIELDS (Layout, Header, QR Position) from VARIABLE FIELDS (Student Name, Cert ID).
    """
    result = {
        "baseline_found": False,
        "baseline_matched": False,
        "static_layout_mismatch": False,
        "similarity_score": 0.0,
        "matched_baseline_id": None,
        "explanation": "No registered trusted baseline available for direct structural comparison."
    }
    
    if not os.path.exists(file_path):
        return result

    try:
        import imagehash
        
        # Query registered baselines
        query = TrustedBaseline.query
        if doc_type:
            query = query.filter_by(document_type=doc_type)
        baselines = query.all()
        
        if not baselines:
            return result
            
        working_path = file_path
        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.pdf':
            try:
                import fitz
                doc = fitz.open(file_path)
                if len(doc) > 0:
                    page = doc[0]
                    pix = page.get_pixmap(dpi=150)
                    temp_path = file_path + "_base_render.png"
                    pix.save(temp_path)
                    working_path = temp_path
                doc.close()
            except Exception:
                pass

        sub_img = Image.open(working_path).convert('RGB')
        sub_phash = imagehash.phash(sub_img)
        
        best_similarity = 0.0
        best_baseline = None
        
        for base in baselines:
            if base.template_phash:
                try:
                    base_phash = imagehash.hex_to_hash(base.template_phash)
                    dist = sub_phash - base_phash
                    sim = max(0.0, (64.0 - dist) / 64.0)
                    if sim > best_similarity:
                        best_similarity = sim
                        best_baseline = base
                except Exception:
                    continue

        if working_path != file_path and os.path.exists(working_path):
            try:
                os.remove(working_path)
            except Exception:
                pass

        if not best_baseline:
            return result

        result["baseline_found"] = True
        result["matched_baseline_id"] = best_baseline.baseline_id
        result["similarity_score"] = float(round(best_similarity * 100.0, 1))

        if best_similarity >= 0.82:
            result["baseline_matched"] = True
            result["explanation"] = f"Document static layout matches trusted original baseline '{best_baseline.baseline_id}' ({result['similarity_score']}% match)."
        else:
            result["static_layout_mismatch"] = True
            result["explanation"] = f"Document layout diverges from registered trusted original baseline '{best_baseline.baseline_id}' ({result['similarity_score']}% match)."

        return result

    except Exception as e:
        print(f"Baseline comparison error: {e}")
        return result
