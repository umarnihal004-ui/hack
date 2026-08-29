import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

from app import create_app
from backend.database.models import db, Document, VerificationResult
from backend.services.pipeline import run_verification_pipeline

app = create_app()

def test_non_document():
    with app.app_context():
        db.create_all()
        
        # Create an image representing a photo of an object (e.g. orange/carrot color blob without text)
        test_file = os.path.join(app.config['UPLOAD_FOLDER'], "test_carrot.png")
        img = np.zeros((500, 500, 3), dtype=np.uint8)
        cv2.circle(img, (250, 250), 180, (0, 140, 255), -1) # Orange circle object
        cv2.imwrite(test_file, img)
        
        doc = Document(
            filename="test_carrot.png",
            original_path=test_file,
            processed_path=test_file,
            document_type="Standard Document",
            file_size=os.path.getsize(test_file)
        )
        db.session.add(doc)
        db.session.commit()
        
        ver = VerificationResult(
            verification_id="DV-2026-NON-DOC",
            document_id=doc.id,
            system_status="PROCESSING"
        )
        db.session.add(ver)
        db.session.commit()
        
        run_verification_pipeline("DV-2026-NON-DOC")
        
        res = VerificationResult.query.filter_by(verification_id="DV-2026-NON-DOC").first()
        print(f"Non-Document Image Classification Status: {res.system_status}")
        print(f"Trust Score: {res.trust_score}")
        print(f"Risk Score: {res.overall_risk_score}")
        print(f"AI Explanation:\n{res.ai_explanation}")
        
        assert res.system_status == "NOT_A_DOCUMENT"
        assert res.trust_score == 0.0
        print("DOCUMENT VALIDITY CLASSIFIER TEST PASSED SUCCESSFULY!")

if __name__ == '__main__':
    test_non_document()
