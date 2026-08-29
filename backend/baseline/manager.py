import json
import uuid
from backend.database.models import db
from backend.baseline.models import TrustedBaseline
from backend.baseline.extractor import extract_baseline_features

def register_trusted_baseline(image_path, issuer_name="NPTEL", doc_type="Degree Certificate"):
    """
    Registers a known genuine document as an official Trusted Baseline.
    Security Enforcement: Only explicit admin/issuer registrations can invoke this routine.
    """
    features = extract_baseline_features(image_path, doc_type, issuer_name)
    if not features:
        return False, "Failed to extract baseline features from image."
        
    baseline_id = f"BASE-{issuer_name.upper()}-{uuid.uuid4().hex[:6].upper()}"
    
    new_baseline = TrustedBaseline(
        baseline_id=baseline_id,
        issuer_name=issuer_name,
        document_type=doc_type,
        template_phash=features["template_phash"],
        template_dhash=features["template_dhash"],
        static_layout_json=json.dumps(features["static_layout"]),
        variable_fields_json=json.dumps(features["variable_fields"])
    )
    
    db.session.add(new_baseline)
    db.session.commit()
    return True, baseline_id
