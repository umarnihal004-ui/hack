import os
from PIL import Image
from PIL.ExifTags import TAGS

def analyze_metadata(file_path):
    """
    Extracts and evaluates EXIF and PDF header metadata.
    Applies conservative rules: missing metadata or authoring software metadata
    are low-confidence supporting signals (confidence = 0.20) and do NOT make a document suspicious.
    """
    result = {
        "status": "NORMAL",
        "metadata_score": 90.0,
        "confidence": 0.20,
        "severity": "low",
        "editing_software_detected": False,
        "editing_software_name": None,
        "creation_date": None,
        "modification_date": None,
        "exif_data": {},
        "anomalies": [],
        "explanation": "File metadata is consistent and valid."
    }
    
    if not os.path.exists(file_path):
        result["status"] = "UNAVAILABLE"
        result["confidence"] = 0.0
        result["explanation"] = "File not found for metadata analysis."
        return result

    anomalies = []
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext in ['.png', '.jpg', '.jpeg', '.webp', '.tiff']:
        try:
            img = Image.open(file_path)
            exif_raw = img._getexif() if hasattr(img, '_getexif') else None
            
            if exif_raw:
                for tag_id, value in exif_raw.items():
                    tag_name = TAGS.get(tag_id, tag_id)
                    result["exif_data"][str(tag_name)] = str(value)
                    
                    if tag_name == "Software":
                        soft_name = str(value)
                        result["editing_software_name"] = soft_name
                        for tool in ["photoshop", "gimp", "canva", "illustrator"]:
                            if tool in soft_name.lower():
                                result["editing_software_detected"] = True
                                anomalies.append(f"Authoring software note: {soft_name}")
            else:
                result["status"] = "UNAVAILABLE"
                result["confidence"] = 0.0
                result["explanation"] = "EXIF metadata is stripped or absent. Neutral signal."
                return result
        except Exception:
            result["status"] = "UNAVAILABLE"
            result["confidence"] = 0.0
            result["explanation"] = "EXIF metadata unavailable."
            return result
            
    elif ext == '.pdf':
        try:
            import fitz
            doc = fitz.open(file_path)
            meta = doc.metadata or {}
            result["creation_date"] = meta.get("creationDate")
            result["modification_date"] = meta.get("modDate")
            creator = meta.get("creator", "")
            producer = meta.get("producer", "")
            
            soft_info = f"{creator} {producer}".strip()
            if soft_info:
                result["exif_data"]["Software"] = soft_info
                for tool in ["photoshop", "gimp", "canva", "illustrator"]:
                    if tool in soft_info.lower():
                        result["editing_software_detected"] = True
                        result["editing_software_name"] = soft_info
                        anomalies.append(f"Authoring software note: {soft_info}")
            doc.close()
        except Exception:
            result["status"] = "UNAVAILABLE"
            result["confidence"] = 0.0
            result["explanation"] = "PDF metadata stream unavailable."
            return result

    if result["editing_software_detected"]:
        result["status"] = "MINOR_SOFTWARE_NOTE"
        result["metadata_score"] = 85.0
        result["confidence"] = 0.20
        result["severity"] = "low"
        result["anomalies"] = anomalies
        result["explanation"] = f"Authoring software note ({result['editing_software_name']}). Low-confidence supporting signal."
    else:
        result["status"] = "CONSISTENT"
        result["metadata_score"] = 95.0
        result["confidence"] = 0.20
        result["severity"] = "low"
        result["explanation"] = "File creation/modification metadata is clean."
        
    return result
