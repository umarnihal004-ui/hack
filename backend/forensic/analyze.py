import cv2
import numpy as np
import os
from PIL import Image, ImageChops, ImageEnhance

def detect_blur(image_path, threshold=100.0):
    """
    Detect blur using variance of the Laplacian.
    Returns (is_blurry, focus_measure)
    """
    try:
        image = cv2.imread(image_path)
        if image is None:
            return False, 0.0
            
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        focus_measure = cv2.Laplacian(gray, cv2.CV_64F).var()
        return focus_measure < threshold, focus_measure
    except Exception as e:
        print(f"Blur detection error: {e}")
        return False, 0.0

def mock_error_level_analysis(image_path):
    """
    Simulated ELA (Error Level Analysis) for MVP purposes.
    Normally we re-compress the image at 95% quality and find the difference.
    Returns a mock anomaly score (0-100) where higher is more suspicious.
    """
    try:
        # In a real implementation:
        # original = Image.open(image_path).convert('RGB')
        # original.save('temp.jpg', 'JPEG', quality=95)
        # compressed = Image.open('temp.jpg')
        # diff = ImageChops.difference(original, compressed)
        # ext = diff.getextrema()
        # max_diff = max([ex[1] for ex in ext])
        # scale = 255.0/max_diff if max_diff != 0 else 1
        # diff = ImageEnhance.Brightness(diff).enhance(scale)
        # score = calculate_anomaly(diff)
        
        # Simulated heuristic based on file size and random noise for demo
        file_size = os.path.getsize(image_path)
        
        # If it's a very large file, maybe more anomalies (just a mock metric)
        base_score = min(file_size / 50000.0, 50.0) 
        
        return base_score
    except:
        return 0.0
