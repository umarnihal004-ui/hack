# DocVerify Universal

AI-Powered Document Forensics, Integrity & Authenticity Verification.

## Overview
DocVerify Universal is a full-stack document verification platform that combines Image Quality Analysis, OCR, Image Forensics, QR/Barcode Decoding, Issuer Verification, and an Evidence Fusion Engine to determine document authenticity and provide an Explainable AI summary.

## Project Structure
- `app.py`: Main Flask application.
- `backend/`: Core business logic, forensic analysis, OCR, AI integration, and database models.
- `frontend/`: HTML, CSS, and JS for the UI (Bootstrap 5).
- `uploads/` & `processed/`: Storage for ingested documents.

## Requirements
- Python 3.11+
- Tesseract OCR (Must be installed on the system and added to PATH)
- (Optional) Claude API Key

## Setup & Installation

1. **Clone/Navigate to the repository**
   ```bash
   cd docverify-universal
   ```

2. **Install Python Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Environment Setup**
   Copy `.env.example` to `.env` and fill in your keys (e.g., Claude API Key).
   ```bash
   cp .env.example .env
   ```

4. **Initialize the Database**
   This script creates the SQLite database and populates it with Mock Issuer Data for testing.
   ```bash
   python init_db.py
   ```

5. **Run the Application**
   ```bash
   python app.py
   ```
   Access the dashboard at `http://127.0.0.1:5000`

## Demo Scenarios Supported
- **Genuine Certificates:** Will pass layout and OCR checks, and match against mock issuer QR databases.
- **Data Mismatches:** If a QR code is valid but the OCR extracted name does not match the issuer database, the fusion engine will heavily penalize the document and flag for manual review.
- **Image Manipulation:** The backend includes a mock Error Level Analysis (ELA) check that affects the forensic sub-score.
