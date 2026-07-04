import os
import random
import numpy as np
from app.worker.celery_app import celery_app
from app.services.property_predictor import PropertyPredictor

predictor = PropertyPredictor()

@celery_app.task(name="app.worker.tasks.run_experiment", bind=True)
def run_experiment(self, experiment_id: int, smiles: str):
    import time

    # Simulate lab time (10-60 seconds)
    sleep_time = random.uniform(10, 60)
    # For testing/demo purposes if fast mode is needed we could reduce this,
    # but keeping as requested.
    if os.getenv("FAST_TEST_MODE"):
        sleep_time = 0.1
    time.sleep(sleep_time)

    # Predict properties
    try:
        prediction = predictor.predict(smiles)
        if prediction is None:
            raise ValueError("Failed to compute properties")

        pred_value = prediction["predicted_value"]
        uncertainty = prediction["uncertainty"]

        # Simulated ground truth = predicted + noise
        noise_std = max(0.05, uncertainty * 0.5)
        ground_truth = pred_value + np.random.normal(0, noise_std)

        return {
            "experiment_id": experiment_id,
            "status": "completed",
            "predicted_properties": prediction,
            "simulated_ground_truth": {"logS": ground_truth}, # Using logS as primary for demo
            "uncertainty": uncertainty
        }
    except Exception as e:
        return {
            "experiment_id": experiment_id,
            "status": "failed",
            "error": str(e)
        }
