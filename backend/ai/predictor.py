from backend.ai.feature_extractor import extract_forensic_feature_vector
from backend.ai.model import DocumentForensicsMLModel

_ML_MODEL_INSTANCE = None

def get_ml_authenticity_score(evidence):
    """
    Evaluates evidence using the ML model if available.
    Returns:
        dict: {
            "ml_score": float or None,
            "ml_available": bool,
            "explanation": str
        }
    """
    global _ML_MODEL_INSTANCE
    if _ML_MODEL_INSTANCE is None:
        _ML_MODEL_INSTANCE = DocumentForensicsMLModel()
        
    feature_vec = extract_forensic_feature_vector(evidence)
    prob = _ML_MODEL_INSTANCE.predict_authenticity_probability(feature_vec)
    
    if prob is not None:
        ml_score = round(prob * 100.0, 1)
        return {
            "ml_score": ml_score,
            "ml_available": True,
            "explanation": f"Scikit-learn model evaluated document authenticity probability at {ml_score}%."
        }
    else:
        return {
            "ml_score": None,
            "ml_available": False,
            "explanation": "No pre-trained ML dataset/model loaded. Relying on rule-based Evidence Fusion engine."
        }
