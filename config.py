"""
config.py
---------
Central place for app settings. Keeping configuration separate from
app.py is good practice: it's the first file you'd change when moving
from your laptop to a real server.
"""

import os

class Config:
    # SECRET_KEY is used by Flask to cryptographically sign session
    # cookies (so users can't tamper with their own login session).
    # In a REAL deployment, set this via an environment variable instead
    # of hard-coding it — see README "Going to production" section.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-this-in-production")

    SQLALCHEMY_DATABASE_URI = "sqlite:///database/app.db"

    # Where the trained model artifacts live (produced by train_model.py)
    MODEL_DIR = "model"
    MODEL_PATH = os.path.join(MODEL_DIR, "best_model.joblib")
    SCALER_PATH = os.path.join(MODEL_DIR, "scaler.joblib")
    FEATURE_ORDER_PATH = os.path.join(MODEL_DIR, "feature_order.json")
    METRICS_PATH = os.path.join(MODEL_DIR, "metrics.json")

    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1 MB max request size (safety)
