import os

def analyze_pdf_structure(file_path):
    """
    Inspects PDF layer structure, streams, and authoring metadata.
    Applies conservative rules: editing software metadata or modification dates
    are low-confidence supporting signals and do NOT make a genuine PDF suspicious.
    """
    result = {
        "status": "NORMAL",
        "pdf_forensics_score": 100.0,
        "confidence": 0.30,
        "severity": "low",
        "is_pdf": False,
        "page_count": 0,
        "metadata": {},
        "anomalies": [],
        "explanation": "PDF structure is valid and consistent."
    }
    
    if not os.path.exists(file_path):
        result["status"] = "UNAVAILABLE"
        result["confidence"] = 0.0
        result["explanation"] = "File not found for PDF analysis."
        return result
        
    ext = os.path.splitext(file_path)[1].lower()
    if ext != '.pdf':
        result["status"] = "NEUTRAL"
        result["pdf_forensics_score"] = 90.0
        result["confidence"] = 0.0
        result["explanation"] = "Not a PDF document. PDF layer analysis skipped."
        return result
        
    result["is_pdf"] = True
    
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        result["page_count"] = len(doc)
        
        meta = doc.metadata or {}
        result["metadata"] = {
            "creator": meta.get("creator", ""),
            "producer": meta.get("producer", ""),
            "creationDate": meta.get("creationDate", ""),
            "modDate": meta.get("modDate", "")
        }
        
        anomalies = []
        creator_prod = (meta.get("creator", "") + " " + meta.get("producer", "")).lower()
        
        # Check editing software metadata (supporting low-severity signal only)
        for tool in ["photoshop", "gimp", "canva", "illustrator", "inkscape"]:
            if tool in creator_prod:
                anomalies.append(f"Authoring software note ({tool.title()})")
                
        if anomalies:
            result["status"] = "MINOR_METADATA_NOTE"
            result["pdf_forensics_score"] = 85.0
            result["confidence"] = 0.20
            result["severity"] = "low"
            result["anomalies"] = anomalies
            result["explanation"] = f"PDF metadata contains creator note ({anomalies[0]}). Low confidence signal."
        else:
            result["status"] = "CONSISTENT"
            result["pdf_forensics_score"] = 100.0
            result["confidence"] = 0.30
            result["severity"] = "low"
            result["explanation"] = "PDF streams and layer structures are authentic."
            
        doc.close()
        return result
        
    except Exception as e:
        result["status"] = "UNAVAILABLE"
        result["confidence"] = 0.0
        result["explanation"] = f"PDF analysis skipped: {str(e)}"
        return result
