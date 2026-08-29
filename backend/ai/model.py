import os
import joblib
from sklearn.ensemble import RandomForestClassifier

DEFAULT_MODEL_PATH = os.path.join(os.path.dirname(__file__), 'docverify_rf_model.pkl')

class DocumentForensicsMLModel:
    def __init__(self, model_path=DEFAULT_MODEL_PATH):
        self.model_path = model_path
        self.model = None
        self._load_or_initialize()
        
    def _load_or_initialize(self):
        if os.path.exists(self.model_path):
            try:
                self.model = joblib.load(self.model_path)
            except Exception as e:
                print(f"Warning: Failed to load ML model file ({e}).")
                self.model = None
        else:
            self.model = None

    def predict_authenticity_probability(self, feature_vector):
        """
        Returns authentic probability (0.0 to 1.0) if trained model exists.
        Returns None if no trained model is available.
        """
        if self.model is None:
            return None
            
        try:
            # Reshape 1D vector to 2D array
            X = feature_vector.reshape(1, -1)
            # Class 1 = Authentic/Genuine, Class 0 = Suspicious/Forged
            probs = self.model.predict_proba(X)
            if probs.shape[1] > 1:
                return float(probs[0][1])
            return float(probs[0][0])
        except Exception as e:
            print(f"ML Inference Error: {e}")
            return None

    def save_model(self, trained_sklearn_model):
        self.model = trained_sklearn_model
        joblib.dump(self.model, self.model_path)
