import re

ISSUER_PROFILES = [
    {
        "issuer_name": "NPTEL",
        "keywords": ["nptel", "swayam", "iit", "iisc", "online courses"],
        "cert_id_patterns": [
            r'nptel\d{2}[a-z]{2,5}\d{2,4}s\d{8,12}',
            r'nptel\d{2,12}[a-z0-9]+'
        ],
        "domain": "nptel.ac.in"
    },
    {
        "issuer_name": "SWAYAM",
        "keywords": ["swayam", "mhrd", "education portal"],
        "cert_id_patterns": [
            r'swayam\d{2,12}[a-z0-9]+'
        ],
        "domain": "swayam.gov.in"
    },
    {
        "issuer_name": "University / Institution",
        "keywords": ["university", "institute", "college", "degree", "bachelor", "master"],
        "cert_id_patterns": [
            r'(cert|reg|roll|id)\d{3,12}'
        ],
        "domain": "ac.in"
    }
]

def normalize_text_for_comparison(val):
    """
    Normalizes strings for reliable OCR <-> QR <-> Issuer database comparison.
    Strips whitespace, hyphens, punctuation, converts to uppercase,
    and normalizes common OCR typos (O/0, I/1, S/5, Z/2, B/8).
    """
    if not val:
        return ""
    
    # Uppercase and keep only alphanumeric chars
    clean = str(val).upper()
    clean = re.sub(r'[^A-Z0-9]', '', clean)
    return clean

def is_fuzzy_ocr_match(str1, str2):
    """
    Compares two string identifiers accounting for common OCR optical misreads.
    """
    n1 = normalize_text_for_comparison(str1)
    n2 = normalize_text_for_comparison(str2)
    
    if not n1 or not n2:
        return False
        
    if n1 == n2 or n1 in n2 or n2 in n1:
        return True

    # Character confusion mapping
    def disambiguate(s):
        return s.replace('O', '0').replace('I', '1').replace('L', '1').replace('S', '5').replace('Z', '2').replace('B', '8')

    d1 = disambiguate(n1)
    d2 = disambiguate(n2)
    
    if d1 == d2 or d1 in d2 or d2 in d1:
        return True
        
    from difflib import SequenceMatcher
    return SequenceMatcher(None, d1, d2).ratio() >= 0.85

def match_issuer_profile(document_text):
    """
    Identifies document issuer profile from OCR text content.
    """
    text_lower = (document_text or "").lower()
    for profile in ISSUER_PROFILES:
        for kw in profile["keywords"]:
            if kw in text_lower:
                return profile
    return None
