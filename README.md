# DocVerify Universal – Upgraded Document Forensics Pipeline

DocVerify Universal is an enterprise-grade document authenticity verification and forensic analysis platform. It inspects digital and physical documents (PDF, PNG, JPG, JPEG, WEBP) across multiple forensic layers, performing evidence fusion, ML inference, and explainable AI scoring to detect potential manipulation or digital forgery.

---

## Forensic Pipeline Architecture

```text
UPLOAD
   ↓
FILE VALIDATION
   ↓
IMAGE / PDF ANALYSIS
   ↓
OCR
 ┌─┴─────────┐
Tesseract  EasyOCR
 └─┬─────────┘
   ↓
OCR CONSISTENCY
   ↓
QR / BARCODE
   ↓
TYPOGRAPHY FORENSICS
   ↓
PDF FORENSICS
   ↓
IMAGE FORENSICS
   ↓
METADATA FORENSICS
   ↓
TEMPLATE SIMILARITY
   ↓
CROSS-FIELD VALIDATION
   ↓
ISSUER VERIFICATION
   ↓
EVIDENCE FUSION
   ↓
TRUST / RISK SCORE
   ↓
EXPLAINABLE RESULT
```

---

## New Capabilities & Forensic Signal Layers

1. **Typography & Font Forensics (`backend/forensic/typography.py`)**
   - PDF font extraction using **PyMuPDF** (`fitz`) and **FontTools**.
   - Inspects font families, names, sizes, styles (bold/italic), font consistency across key-value fields, and font embedding.
2. **PDF Structural Forensics (`backend/forensic/pdf_forensics.py`)**
   - Page dimensions, text blocks, text positions, embedded images & dimensions.
   - Creation/modification dates, authoring software detection, text/image layer stream differences.
3. **Advanced Image Forensics (`backend/forensic/image_analysis.py`)**
   - 16-patch regional noise variance check (Laplacian variance).
   - Edge gradient sharpness around text/signatures/seals/photos.
   - Texture analysis via Local Binary Patterns (**scikit-image**).
   - Structural similarity (**SSIM**) comparison against trusted templates.
   - Error Level Analysis (**ELA**) for JPEG re-compression anomalies.
4. **ImageHash Template Comparison (`backend/forensic/template_matching.py`)**
   - Perceptual hash (`phash`) and difference hash (`dhash`) layout comparison using **ImageHash**.
5. **Dual OCR Verification (`backend/ocr/easyocr_service.py` & `backend/ocr/extract.py`)**
   - Runs **Tesseract OCR** and **EasyOCR** concurrently.
   - Compares extracted key fields (Name, Register No, Cert No, Date, Course, Grade) and flags OCR disagreement warnings.
6. **Metadata Forensics (`backend/forensic/metadata.py`)**
   - EXIF and PDF header metadata inspection.
   - Identifies photo editing software (Photoshop, Canva, GIMP, Illustrator) and optional **ExifTool** integration.
7. **Configurable Evidence Fusion & ML Architecture (`backend/scoring/`, `backend/ai/`)**
   - Configurable weights in `backend/scoring/config.py`.
   - Generates **Trust Score** (0-100), **Risk Score** (0-100), and status (`GENUINE`, `SUSPICIOUS`, `HIGH RISK`).
   - Scikit-Learn feature vector model wrapper with graceful fallback.
8. **Explainable AI Result Engine (`backend/ai/claude.py`)**
   - Transparent, numbered observations for all anomalies.
   - Cautious AI indicators: *"Potentially AI-generated or digitally manipulated"*.

---

## Installation & Setup

### 1. Requirements

Ensure Python 3.9+ is installed along with Tesseract OCR.

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

Installed packages include:
- `Flask`, `Flask-CORS`, `SQLAlchemy`, `Werkzeug`
- `fonttools`
- `PyMuPDF` (`fitz`)
- `scikit-image`
- `ImageHash`
- `scikit-learn`
- `easyocr`
- `numpy`
- `opencv-python`
- `Pillow`
- `pytesseract`
- `pyzbar`
- `anthropic`
- `python-dotenv`

### 3. Initialize Database & Run Server

```bash
python init_db.py
python app.py
```

Access the application at `http://127.0.0.1:5000`.
