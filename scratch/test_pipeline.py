import os
import sys

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

from app import create_app
from backend.database.models import db, Document, VerificationResult, IssuerRecord
from backend.services.pipeline import run_verification_pipeline

app = create_app()

def test_full_pipeline():
    with app.app_context():
        # Ensure database tables exist
        db.create_all()
        
        # Populate mock issuer record if missing
        if not IssuerRecord.query.filter_by(document_id_string="CERT123").first():
            issuer = IssuerRecord(
                document_id_string="CERT123",
                issuer_name="Stanford University",
                subject_name="John Doe",
                document_type="Degree Certificate"
            )
            db.session.add(issuer)
            db.session.commit()

        print("--- Testing Forensic Pipeline ---")
        
        # 1. Create a dummy test file for verification
        test_dir = os.path.join(app.config['UPLOAD_FOLDER'])
        os.makedirs(test_dir, exist_ok=True)
        test_file = os.path.join(test_dir, "test_doc.png")
        
        import cv2
        import numpy as np
        # Create synthetic document image
        img = np.ones((600, 800, 3), dtype=np.uint8) * 255
        cv2.putText(img, "Degree Certificate", (250, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,0,0), 2)
        cv2.putText(img, "Name: John Doe", (100, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,0), 2)
        cv2.putText(img, "Register No: CERT123", (100, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,0), 2)
        cv2.imwrite(test_file, img)
        
        # Insert document record
        doc = Document(
            filename="test_doc.png",
            original_path=test_file,
            processed_path=test_file,
            document_type="Degree Certificate",
            file_size=os.path.getsize(test_file)
        )
        db.session.add(doc)
        db.session.commit()
        
        ver = VerificationResult(
            verification_id="DV-2026-TEST01",
            document_id=doc.id,
            system_status="PROCESSING"
        )
        db.session.add(ver)
        db.session.commit()
        
        # Run pipeline
        success = run_verification_pipeline("DV-2026-TEST01")
        
        # Retrieve results
        res = VerificationResult.query.filter_by(verification_id="DV-2026-TEST01").first()
        print(f"Pipeline Execution Success: {success}")
        print(f"Status: {res.system_status}")
        print(f"Trust Score: {res.trust_score}")
        print(f"Risk Score: {res.overall_risk_score}")
        print(f"OCR Score: {res.ocr_score}")
        print(f"Typography Score: {res.typography_score}")
        print(f"PDF Score: {res.pdf_score}")
        print(f"Forensic Image Score: {res.forensic_score}")
        print(f"Template Score: {res.template_score}")
        print(f"Metadata Score: {res.metadata_score}")
        print(f"AI Explanation:\n{res.ai_explanation}")
        
        assert res.system_status in ["GENUINE", "SUSPICIOUS", "HIGH RISK"]
        assert res.trust_score is not None
        assert res.overall_risk_score is not None
        print("ALL FORENSIC PIPELINE TESTS PASSED SUCCESSFULY!")

if __name__ == '__main__':
    test_full_pipeline()
