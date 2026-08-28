import cv2
import numpy as np
import os
from PIL import Image

def preprocess_image(input_path, output_path):
    """
    Preprocess image for OCR and Forensic analysis.
    - Read image using OpenCV
    - Convert to Grayscale for OCR
    - Apply denoising
    - Save processed copy
    """
    try:
        # For PDFs, this MVP requires a conversion step.
        # Since standard OpenCV can't read PDF, we will skip PDF conversion for now 
        # or assume input is already converted to an image.
        if input_path.lower().endswith('.pdf'):
            # Basic fallback for MVP: we can't easily preprocess PDFs without pdf2image and poppler.
            # We'll just return the original path for PDF and handle it in OCR if needed.
            return input_path
            
        img = cv2.imread(input_path)
        if img is None:
            return None
            
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Denoising
        denoised = cv2.fastNlMeansDenoising(gray, h=30)
        
        # Adaptive Thresholding for better OCR
        thresh = cv2.adaptiveThreshold(denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        
        cv2.imwrite(output_path, thresh)
        return output_path
        
    except Exception as e:
        print(f"Preprocessing error: {e}")
        return input_path # Fallback to original
