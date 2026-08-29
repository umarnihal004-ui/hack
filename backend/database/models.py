from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='reviewer') # admin, reviewer

class Document(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    original_path = db.Column(db.String(512), nullable=False)
    processed_path = db.Column(db.String(512))
    upload_time = db.Column(db.DateTime, default=datetime.utcnow)
    mime_type = db.Column(db.String(50))
    file_size = db.Column(db.Integer)
    document_type = db.Column(db.String(50)) # Certificate, Invoice, ID, etc.
    document_hash = db.Column(db.String(64), unique=True) # For duplicate detection
    
    verifications = db.relationship('VerificationResult', backref='document', lazy=True)

class VerificationResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    verification_id = db.Column(db.String(20), unique=True, nullable=False) # e.g. DV-2026-A82F91
    document_id = db.Column(db.Integer, db.ForeignKey('document.id'), nullable=False)
    
    # Forensic Scores (0-100)
    trust_score = db.Column(db.Float)
    overall_risk_score = db.Column(db.Float)
    ocr_score = db.Column(db.Float)
    layout_score = db.Column(db.Float)
    forensic_score = db.Column(db.Float)
    typography_score = db.Column(db.Float)
    pdf_score = db.Column(db.Float)
    template_score = db.Column(db.Float)
    metadata_score = db.Column(db.Float)
    
    # Authenticity Statuses
    issuer_status = db.Column(db.String(50)) # VERIFIED, NOT_FOUND, MISMATCH, UNAVAILABLE
    signature_status = db.Column(db.String(50)) # VALID, INVALID, UNAVAILABLE
    qr_status = db.Column(db.String(50)) # DECODED, MISMATCH, UNAVAILABLE
    
    # Final Result
    system_status = db.Column(db.String(50)) # GENUINE, SUSPICIOUS, HIGH RISK
    ai_explanation = db.Column(db.Text)
    evidence_json = db.Column(db.Text) # Complete JSON string of all forensic evidence
    
    # Human Review
    human_decision = db.Column(db.String(50))
    reviewer_notes = db.Column(db.Text)
    reviewed_at = db.Column(db.DateTime)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class IssuerRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    document_id_string = db.Column(db.String(100), unique=True, nullable=False) # e.g. CERT123
    issuer_name = db.Column(db.String(100), nullable=False)
    subject_name = db.Column(db.String(100))
    document_type = db.Column(db.String(50))
    issue_date = db.Column(db.Date)
    status = db.Column(db.String(20), default='ACTIVE') # ACTIVE, REVOKED
    data_payload = db.Column(db.Text) # JSON string for flexible data matching
