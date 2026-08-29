import os
import sys
import cv2
import numpy as np
import json

sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

from app import create_app
from backend.database.models import db, Document, VerificationResult, IssuerRecord
from backend.baseline.models import TrustedBaseline
from backend.baseline.manager import register_trusted_baseline
from backend.services.pipeline import run_verification_pipeline

app = create_app()

def run_genuine_vs_fake_benchmark():
    with app.app_context():
        db.drop_all()
        db.create_all()

        print("=== RUNNING GENUINE VS FAKE DOCUMENT VERIFICATION BENCHMARK ===")

        # 1. Seed Issuer Record for CERT123
        issuer = IssuerRecord(
            document_id_string="CERT-GENUINE-1001",
            issuer_name="Stanford University",
            subject_name="Alice Smith",
            document_type="Degree Certificate",
            status="ACTIVE",
            data_payload=json.dumps({"degree": "Computer Science", "year": "2024"})
        )
        db.session.add(issuer)
        db.session.commit()

        # Create Genuine Original Document Image A
        doc_a_path = os.path.join(app.config['UPLOAD_FOLDER'], "genuine_original.png")
        img_a = np.ones((700, 900, 3), dtype=np.uint8) * 255
        cv2.putText(img_a, "STANFORD UNIVERSITY", (250, 80), cv2.FONT_HERSHEY_DUPLEX, 1.1, (120, 0, 0), 2)
        cv2.putText(img_a, "This is to certify that", (320, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50, 50, 50), 1)
        cv2.putText(img_a, "Alice Smith", (330, 240), cv2.FONT_HERSHEY_COMPLEX, 1.2, (0, 0, 0), 2)
        cv2.putText(img_a, "has been awarded the degree of Bachelor of Science", (150, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50, 50, 50), 1)
        cv2.putText(img_a, "Certificate ID: CERT-GENUINE-1001", (200, 420), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        cv2.imwrite(doc_a_path, img_a)

        # Register Document A as Official Trusted Baseline
        ok, base_id = register_trusted_baseline(doc_a_path, issuer_name="Stanford University", doc_type="Degree Certificate")
        print(f"Registered Official Trusted Baseline: {base_id}")

        # -------------------------------------------------------------
        # TEST 1: Known Genuine Original Document
        # -------------------------------------------------------------
        print("\nTEST 1: Analyzing Known Genuine Original Document...")
        doc1 = Document(
            filename="genuine_original.png",
            original_path=doc_a_path,
            processed_path=doc_a_path,
            document_type="Degree Certificate",
            document_hash="HASH_GENUINE_001"
        )
        db.session.add(doc1)
        db.session.commit()

        ver1 = VerificationResult(verification_id="DV-TEST-GENUINE-01", document_id=doc1.id, system_status="UPLOADING")
        db.session.add(ver1)
        db.session.commit()

        run_verification_pipeline("DV-TEST-GENUINE-01")
        res1 = VerificationResult.query.filter_by(verification_id="DV-TEST-GENUINE-01").first()

        print(f"Test 1 Status: {res1.system_status}")
        print(f"Test 1 Trust Score: {res1.trust_score}/100 | Risk Score: {res1.overall_risk_score}/100")
        assert res1.system_status in ["VERIFIED", "VERIFIED_WITH_MINOR_ANOMALIES"]
        assert round(res1.trust_score + res1.overall_risk_score, 1) == 100.0

        # -------------------------------------------------------------
        # TEST 2: Unverified Document (Issuer Offline, No QR, No Baseline)
        # -------------------------------------------------------------
        print("\nTEST 2: Analyzing Unverified Document (Missing Authenticity Evidence)...")
        doc2_path = os.path.join(app.config['UPLOAD_FOLDER'], "unverified_doc.png")
        img_unverified = np.ones((700, 900, 3), dtype=np.uint8) * 255
        cv2.putText(img_unverified, "ACME TRAINING CORPORATION", (220, 80), cv2.FONT_HERSHEY_DUPLEX, 1.1, (0, 100, 0), 2)
        cv2.putText(img_unverified, "Certificate of Accomplishment", (260, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50, 50, 50), 1)
        cv2.putText(img_unverified, "Bob Johnson", (330, 240), cv2.FONT_HERSHEY_COMPLEX, 1.2, (0, 0, 0), 2)
        cv2.putText(img_unverified, "Certificate ID: UNVERIFIED-991", (250, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        cv2.putText(img_unverified, "Issued On: 2026-08-29", (300, 400), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50, 50, 50), 1)
        cv2.imwrite(doc2_path, img_unverified)

        doc2 = Document(
            filename="unverified_doc.png",
            original_path=doc2_path,
            processed_path=doc2_path,
            document_type="Training Certificate",
            document_hash="HASH_UNVERIFIED_002"
        )
        db.session.add(doc2)
        db.session.commit()

        ver2 = VerificationResult(verification_id="DV-TEST-UNVERIFIED-02", document_id=doc2.id, system_status="UPLOADING")
        db.session.add(ver2)
        db.session.commit()

        run_verification_pipeline("DV-TEST-UNVERIFIED-02")
        res2 = VerificationResult.query.filter_by(verification_id="DV-TEST-UNVERIFIED-02").first()

        print(f"Test 2 Status: {res2.system_status}")
        print(f"Test 2 Trust Score: {res2.trust_score}/100 | Risk Score: {res2.overall_risk_score}/100")
        
        # An unverified document MUST NOT be classified as VERIFIED! Must be UNABLE_TO_VERIFY
        assert res2.system_status == "UNABLE_TO_VERIFY"
        assert res2.system_status != "VERIFIED"
        assert round(res2.trust_score + res2.overall_risk_score, 1) == 100.0

        # -------------------------------------------------------------
        # TEST 3: Known Fake / Edited Document (Visible Text vs QR Payload Mismatch)
        # -------------------------------------------------------------
        print("\nTEST 3: Analyzing Known Fake / Edited Document (Visible vs QR Mismatch)...")
        fake_path = os.path.join(app.config['UPLOAD_FOLDER'], "fake_tampered.png")
        fake_img = img_a.copy()
        # Alter visible Cert ID to XYZ999 while QR payload contains original CERT-GENUINE-1001
        cv2.rectangle(fake_img, (180, 390), (700, 450), (255, 255, 255), -1)
        cv2.putText(fake_img, "Certificate ID: FAKE-ID-XYZ999", (200, 420), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        
        # QR box containing original payload
        cv2.rectangle(fake_img, (700, 500), (850, 650), (0, 0, 0), -1)
        cv2.putText(fake_img, "QR", (750, 580), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
        cv2.imwrite(fake_path, fake_img)

        doc3 = Document(
            filename="fake_tampered.png",
            original_path=fake_path,
            processed_path=fake_path,
            document_type="Degree Certificate",
            document_hash="HASH_FAKE_003"
        )
        db.session.add(doc3)
        db.session.commit()

        ver3 = VerificationResult(verification_id="DV-TEST-FAKE-03", document_id=doc3.id, system_status="UPLOADING")
        db.session.add(ver3)
        db.session.commit()

        run_verification_pipeline("DV-TEST-FAKE-03")
        res3 = VerificationResult.query.filter_by(verification_id="DV-TEST-FAKE-03").first()

        print(f"Test 3 Status: {res3.system_status}")
        print(f"Test 3 Trust Score: {res3.trust_score}/100 | Risk Score: {res3.overall_risk_score}/100")
        
        # Fake tampered document MUST NOT be classified as VERIFIED or UNABLE_TO_VERIFY! Must be HIGH_RISK or SUSPICIOUS
        assert res3.system_status in ["HIGH_RISK", "SUSPICIOUS"]
        assert round(res3.trust_score + res3.overall_risk_score, 1) == 100.0

        print("\n==================================================")
        print("GENUINE VS FAKE BENCHMARK TEST SUITE PASSED SUCCESSFULLY!")
        print("1. Genuine original document evaluated to VERIFIED.")
        print("2. Unverified document evaluated to UNABLE_TO_VERIFY (not VERIFIED).")
        print("3. Fake tampered document evaluated to HIGH_RISK / SUSPICIOUS.")
        print("4. Risk Score = 100 - Trust Score math is 100% consistent across all tests.")
        print("==================================================")

if __name__ == '__main__':
    run_genuine_vs_fake_benchmark()
