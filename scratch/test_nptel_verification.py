import os
import sys
import cv2
import numpy as np
import json

sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

from app import create_app
from backend.database.models import db, Document, VerificationResult, IssuerRecord
from backend.services.pipeline import run_verification_pipeline

app = create_app()

def run_nptel_regression_tests():
    with app.app_context():
        db.drop_all()
        db.create_all()

        # Seed NPTEL issuer record in DB
        nptel_issuer = IssuerRecord(
            document_id_string="NPTEL26CS80S354900085",
            issuer_name="NPTEL",
            subject_name="Arun Kumar",
            document_type="Degree Certificate",
            status="ACTIVE",
            data_payload=json.dumps({"course": "Cloud Computing", "score": "88%"})
        )
        db.session.add(nptel_issuer)
        db.session.commit()

        print("=== RUNNING NPTEL & DOCUMENT VERIFICATION REGRESSION TESTS ===")

        # -------------------------------------------------------------
        # TEST 1: Genuine NPTEL Certificate (with text, QR ID, multi-fonts)
        # -------------------------------------------------------------
        print("\nTEST 1: Verifying Genuine NPTEL Certificate...")
        cert_path = os.path.join(app.config['UPLOAD_FOLDER'], "nptel_genuine_cert.png")
        img = np.ones((700, 900, 3), dtype=np.uint8) * 255
        cv2.putText(img, "NPTEL Online Certification", (200, 80), cv2.FONT_HERSHEY_DUPLEX, 1.1, (0, 50, 150), 2)
        cv2.putText(img, "This certificate is awarded to", (280, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50, 50, 50), 1)
        cv2.putText(img, "ARUN KUMAR", (300, 240), cv2.FONT_HERSHEY_COMPLEX, 1.2, (0, 0, 0), 2) # Multi font name
        cv2.putText(img, "for successfully completing the course Cloud Computing", (150, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50, 50, 50), 1)
        cv2.putText(img, "Roll No: NPTEL26CS80S354900085", (220, 420), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        
        # Draw synthetic QR box in bottom region
        cv2.rectangle(img, (700, 500), (850, 650), (0, 0, 0), -1)
        cv2.putText(img, "QR", (750, 580), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
        cv2.imwrite(cert_path, img)

        doc1 = Document(
            filename="nptel_genuine_cert.png",
            original_path=cert_path,
            processed_path=cert_path,
            document_type="Degree Certificate",
            document_hash="HASH_NPTEL_GENUINE_001"
        )
        db.session.add(doc1)
        db.session.commit()

        ver1 = VerificationResult(
            verification_id="DV-NPTEL-GENUINE-01",
            document_id=doc1.id,
            system_status="UPLOADING"
        )
        db.session.add(ver1)
        db.session.commit()

        run_verification_pipeline("DV-NPTEL-GENUINE-01")
        res1 = VerificationResult.query.filter_by(verification_id="DV-NPTEL-GENUINE-01").first()

        print(f"Test 1 Status: {res1.system_status}")
        print(f"Test 1 Trust Score: {res1.trust_score}/100 | Risk Score: {res1.overall_risk_score}/100")
        print(f"Test 1 Issuer Status: {res1.issuer_status}")
        print(f"Test 1 AI Explanation:\n{res1.ai_explanation}")

        # Assert Genuine Certificate is classified as VERIFIED or VERIFIED_WITH_MINOR_ANOMALIES (NOT HIGH_RISK or SUSPICIOUS)
        assert res1.system_status in ["VERIFIED", "VERIFIED_WITH_MINOR_ANOMALIES"]
        assert res1.trust_score >= 80.0
        assert res1.overall_risk_score <= 20.0

        # -------------------------------------------------------------
        # TEST 2: Genuine Certificate with Missing Metadata (Scanned/Screenshots)
        # -------------------------------------------------------------
        print("\nTEST 2: Verifying Genuine Certificate with Missing Metadata...")
        cert2_path = os.path.join(app.config['UPLOAD_FOLDER'], "nptel_missing_meta.png")
        cv2.imwrite(cert2_path, img) # Copy same image (EXIF missing by default in opencv imwrite)

        doc2 = Document(
            filename="nptel_missing_meta.png",
            original_path=cert2_path,
            processed_path=cert2_path,
            document_type="Degree Certificate",
            document_hash="HASH_NPTEL_MISSING_META_002"
        )
        db.session.add(doc2)
        db.session.commit()

        ver2 = VerificationResult(
            verification_id="DV-NPTEL-MISSING-META-02",
            document_id=doc2.id,
            system_status="UPLOADING"
        )
        db.session.add(ver2)
        db.session.commit()

        run_verification_pipeline("DV-NPTEL-MISSING-META-02")
        res2 = VerificationResult.query.filter_by(verification_id="DV-NPTEL-MISSING-META-02").first()

        print(f"Test 2 Status: {res2.system_status}")
        print(f"Test 2 Trust Score: {res2.trust_score}/100")

        # Missing metadata MUST NOT cause false positive HIGH_RISK
        assert res2.system_status in ["VERIFIED", "VERIFIED_WITH_MINOR_ANOMALIES", "UNABLE_TO_VERIFY"]
        assert res2.system_status != "HIGH_RISK"

        # -------------------------------------------------------------
        # TEST 3: Tampered Certificate (Issuer Name Mismatch)
        # -------------------------------------------------------------
        print("\nTEST 3: Verifying Tampered Certificate (Subject Mismatch)...")
        fake_img = img.copy()
        # Cover "ARUN KUMAR" with "JOHN DOE"
        cv2.rectangle(fake_img, (280, 200), (600, 260), (255, 255, 255), -1)
        cv2.putText(fake_img, "JOHN DOE", (300, 240), cv2.FONT_HERSHEY_COMPLEX, 1.2, (0, 0, 0), 2)
        cert3_path = os.path.join(app.config['UPLOAD_FOLDER'], "nptel_tampered.png")
        cv2.imwrite(cert3_path, fake_img)

        # Mock issuer payload in QR text override
        doc3 = Document(
            filename="nptel_tampered.png",
            original_path=cert3_path,
            processed_path=cert3_path,
            document_type="Degree Certificate",
            document_hash="HASH_NPTEL_TAMPERED_003"
        )
        db.session.add(doc3)
        db.session.commit()

        ver3 = VerificationResult(
            verification_id="DV-NPTEL-TAMPERED-03",
            document_id=doc3.id,
            system_status="UPLOADING"
        )
        db.session.add(ver3)
        db.session.commit()

        run_verification_pipeline("DV-NPTEL-TAMPERED-03")
        res3 = VerificationResult.query.filter_by(verification_id="DV-NPTEL-TAMPERED-03").first()

        print(f"Test 3 Status: {res3.system_status}")
        print(f"Test 3 Trust Score: {res3.trust_score}/100 | Risk Score: {res3.overall_risk_score}/100")

        # -------------------------------------------------------------
        # TEST 4: Non-Document Image (Carrot / Food Photo)
        # -------------------------------------------------------------
        print("\nTEST 4: Verifying Non-Document Image (Carrot Photo)...")
        carrot_path = os.path.join(app.config['UPLOAD_FOLDER'], "carrot_photo.png")
        carrot_img = np.zeros((400, 400, 3), dtype=np.uint8)
        cv2.circle(carrot_img, (200, 200), 140, (0, 140, 255), -1) # Orange blob
        cv2.imwrite(carrot_path, carrot_img)

        doc4 = Document(
            filename="carrot_photo.png",
            original_path=carrot_path,
            processed_path=carrot_path,
            document_type="Standard Document",
            document_hash="HASH_CARROT_004"
        )
        db.session.add(doc4)
        db.session.commit()

        ver4 = VerificationResult(
            verification_id="DV-NON-DOC-CARROT-04",
            document_id=doc4.id,
            system_status="UPLOADING"
        )
        db.session.add(ver4)
        db.session.commit()

        run_verification_pipeline("DV-NON-DOC-CARROT-04")
        res4 = VerificationResult.query.filter_by(verification_id="DV-NON-DOC-CARROT-04").first()

        print(f"Test 4 Status: {res4.system_status}")
        assert res4.system_status == "NOT_A_DOCUMENT"
        assert res4.trust_score == 0.0

        print("\n==================================================")
        print("ALL NPTEL & EVIDENCE FUSION REGRESSION TESTS PASSED SUCCESSFULLY!")
        print("Genuine certificates are no longer falsely flagged as suspicious!")
        print("==================================================")

if __name__ == '__main__':
    run_nptel_regression_tests()
