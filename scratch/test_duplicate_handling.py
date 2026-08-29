import os
import sys

sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

from app import create_app
from backend.database.models import db, Document, VerificationResult
import cv2
import numpy as np

app = create_app()

def test_duplicate_upload_workflow():
    with app.app_context():
        # Initialize clean DB state
        db.drop_all()
        db.create_all()

        client = app.test_client()

        print("=== RUNNING DUPLICATE DOCUMENT HANDLER TESTS ===")

        # Create dummy image document A
        doc_a_path = os.path.join(app.config['UPLOAD_FOLDER'], "test_cert_A.png")
        img_a = np.ones((600, 800, 3), dtype=np.uint8) * 255
        cv2.putText(img_a, "Official Degree Certificate", (150, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,0,0), 2)
        cv2.putText(img_a, "Name: Alice Smith", (100, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,0), 2)
        cv2.putText(img_a, "Register No: REG-8819", (100, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,0), 2)
        cv2.imwrite(doc_a_path, img_a)

        # TEST 1: Upload new Document A
        print("\nTEST 1: Uploading New Document A...")
        with open(doc_a_path, 'rb') as f:
            res1 = client.post('/api/upload', data={'document': f}, content_type='multipart/form-data')

        print(f"Test 1 Response Status: {res1.status_code}")
        data1 = res1.get_json()
        print(f"Test 1 Payload: {data1}")
        assert res1.status_code == 200
        assert data1['status'] == 'success'
        assert 'verification_id' in data1
        ver_id_1 = data1['verification_id']
        doc_id_1 = data1['document_id']

        # TEST 2: Upload EXACT SAME Document A again (Duplicate Check)
        print("\nTEST 2: Uploading Exact Same Document A Again...")
        with open(doc_a_path, 'rb') as f:
            res2 = client.post('/api/upload', data={'document': f}, content_type='multipart/form-data')

        print(f"Test 2 Response Status: {res2.status_code}")
        data2 = res2.get_json()
        print(f"Test 2 Payload: {data2}")
        assert res2.status_code == 409
        assert data2['status'] == 'duplicate'
        assert data2['message'] == 'This document has already been analyzed.'
        assert data2['document_id'] == doc_id_1
        assert data2['verification_id'] == ver_id_1
        assert 'result_url' in data2

        # TEST 3: Upload a Different Document B
        print("\nTEST 3: Uploading Different Document B...")
        doc_b_path = os.path.join(app.config['UPLOAD_FOLDER'], "test_cert_B.png")
        img_b = np.ones((600, 800, 3), dtype=np.uint8) * 255
        cv2.putText(img_b, "Invoice #1092", (200, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,0,0), 2)
        cv2.putText(img_b, "Total: $1,250", (100, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,0), 2)
        cv2.imwrite(doc_b_path, img_b)

        with open(doc_b_path, 'rb') as f:
            res3 = client.post('/api/upload', data={'document': f}, content_type='multipart/form-data')

        print(f"Test 3 Response Status: {res3.status_code}")
        data3 = res3.get_json()
        print(f"Test 3 Payload: {data3}")
        assert res3.status_code == 200
        assert data3['status'] == 'success'
        assert data3['document_id'] != doc_id_1

        # TEST 4: Upload Modified Version of Document A (Different Hash)
        print("\nTEST 4: Uploading Modified Version of Document A...")
        doc_a_mod_path = os.path.join(app.config['UPLOAD_FOLDER'], "test_cert_A_mod.png")
        img_a_mod = img_a.copy()
        cv2.putText(img_a_mod, "MODIFIED DATE: 2026-08-29", (100, 350), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,0), 2)
        cv2.imwrite(doc_a_mod_path, img_a_mod)

        with open(doc_a_mod_path, 'rb') as f:
            res4 = client.post('/api/upload', data={'document': f}, content_type='multipart/form-data')

        print(f"Test 4 Response Status: {res4.status_code}")
        data4 = res4.get_json()
        print(f"Test 4 Payload: {data4}")
        assert res4.status_code == 200
        assert data4['status'] == 'success'

        # TEST 5: Analyze Again Option for Document A
        print("\nTEST 5: Executing 'Analyze Again' for Document A...")
        with open(doc_a_path, 'rb') as f:
            res5 = client.post('/api/upload', data={'document': f, 'reanalyze': 'true'}, content_type='multipart/form-data')

        print(f"Test 5 Response Status: {res5.status_code}")
        data5 = res5.get_json()
        print(f"Test 5 Payload: {data5}")
        assert res5.status_code == 200
        assert data5['status'] == 'success'
        assert data5['is_reanalysis'] == True
        assert data5['document_id'] == doc_id_1
        assert data5['verification_id'] != ver_id_1

        # Check total Document rows vs VerificationResult rows in database
        doc_count = Document.query.count()
        ver_count = VerificationResult.query.count()
        print(f"\nDatabase State Verification:")
        print(f"Total Unique Document Records: {doc_count}")
        print(f"Total Verification Result Records: {ver_count}")

        # Document A should have 2 VerificationResult records (Initial + Re-analysis)
        doc_a_vers = VerificationResult.query.filter_by(document_id=doc_id_1).all()
        assert len(doc_a_vers) == 2

        print("\n==================================================")
        print("ALL 5 DUPLICATE HANDLING TEST SCENARIOS PASSED SUCCESSFULLY!")
        print("No sqlite3.IntegrityError was thrown!")
        print("==================================================")

if __name__ == '__main__':
    test_duplicate_upload_workflow()
