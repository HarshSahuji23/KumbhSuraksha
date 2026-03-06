# backend/risk_predictor.py
import numpy as np, os, joblib
class RiskPredictor:
    def __init__(self, model_path=None):
        self.model_path = model_path or os.getenv('RISK_MODEL')
        self.model = None
        if self.model_path and os.path.exists(self.model_path):
            try:
                self.model = joblib.load(self.model_path)
            except Exception as e:
                print('Failed to load model', e)

    def compute_features(self, detections, heatmap=None, sensors=None):
        crowd_count = len(detections)
        heat_mean = float(heatmap.mean()) if heatmap is not None else 0.0
        sensor_pressure = sensors.get('pressure',0.0) if sensors else 0.0
        return np.array([[crowd_count, heat_mean, sensor_pressure]])

    def predict_risk(self, detections, heatmap=None, sensors=None):
        features = self.compute_features(detections, heatmap, sensors)
        if self.model:
            try:
                prob = self.model.predict_proba(features)[0,1]
                return float(prob)
            except Exception:
                pass
        crowd_count = int(features[0,0])
        score = min(1.0, (crowd_count / 150.0) + features[0,1]*0.01 + features[0,2]*0.001)
        return float(score)
