from datetime import datetime
from backend.database.models import db

class TrustedBaseline(db.Model):
    """
    Stores registered trusted original document baselines.
    Only explicit admin/issuer registrations become baselines.
    """
    id = db.Column(db.Integer, primary_key=True)
    baseline_id = db.Column(db.String(50), unique=True, nullable=False) # e.g. BASE-NPTEL-CERT-01
    issuer_name = db.Column(db.String(100), nullable=False)
    document_type = db.Column(db.String(50), nullable=False)
    template_phash = db.Column(db.String(64))
    template_dhash = db.Column(db.String(64))
    static_layout_json = db.Column(db.Text) # JSON string of static field coordinates/features
    variable_fields_json = db.Column(db.Text) # JSON string of expected variable field slots
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
