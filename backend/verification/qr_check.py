import cv2
from pyzbar.pyzbar import decode
import json

def scan_qr_barcode(image_path):
    """
    Scans image for QR codes or Barcodes.
    Returns list of decoded data strings.
    """
    try:
        image = cv2.imread(image_path)
        if image is None:
            return []
            
        decoded_objects = decode(image)
        results = []
        for obj in decoded_objects:
            # Type could be 'QRCODE' or 'CODE128', etc.
            data = obj.data.decode('utf-8')
            results.append({
                'type': obj.type,
                'data': data
            })
        return results
    except Exception as e:
        print(f"QR/Barcode scan error: {e}")
        return []

def verify_against_issuer(qr_data, issuer_records):
    """
    Matches extracted QR data against mock issuer records.
    """
    # Simple logic for demo
    for record in issuer_records:
        if record.document_id_string in qr_data:
            return "VERIFIED", record
    return "NOT_FOUND", None
