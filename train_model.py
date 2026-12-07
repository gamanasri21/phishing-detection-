"""
train_model.py
---------------
This script does the full machine learning pipeline:

  1. Load dataset/phishing_dataset.csv
  2. Clean it (handle missing/duplicate/invalid rows)
  3. Turn every URL into numeric features (feature engineering) using
     utils/feature_extraction.py
  4. Split into train/test sets
  5. Scale the features
  6. Train FIVE different algorithms:
       - Random Forest
       - Decision Tree
       - Logistic Regression
       - Support Vector Machine (SVM)
       - Naive Bayes
  7. Evaluate every model: accuracy, precision, recall, F1, confusion
     matrix, ROC curve
  8. Pick the best model (highest F1-score, a balanced metric) and save:
       model/best_model.joblib     <- the trained model
       model/scaler.joblib         <- the fitted StandardScaler
       model/feature_order.json    <- the exact column order to feed it
       model/metrics.json          <- all metrics for every model (used by
                                       the admin dashboard "Model Info" card)
       model/confusion_matrices/*.png
       model/roc_curves.png

Run:  python train_model.py
"""

import json
import os
import time

import joblib
import matplotlib
matplotlib.use("Agg")  # no GUI needed, just save PNG files
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_score,
    recall_score, roc_curve, auc,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

from utils.feature_extraction import FEATURE_ORDER, extract_features

DATASET_PATH = os.path.join("dataset", "phishing_dataset.csv")
MODEL_DIR = "model"
CM_DIR = os.path.join(MODEL_DIR, "confusion_matrices")


def load_and_clean_data():
    print("Step 1/6: Loading dataset ...")
    df = pd.read_csv(DATASET_PATH)

    # ---- Handle missing values ----
    before = len(df)
    df = df.dropna(subset=["url", "label"])
    df["url"] = df["url"].astype(str).str.strip()
    df = df[df["url"] != ""]
    df = df.drop_duplicates(subset=["url"])
    after = len(df)
    print(f"  Removed {before - after} rows with missing/duplicate/blank values.")

    # ---- Feature engineering ----
    print("Step 2/6: Extracting features from every URL (feature engineering) ...")
    feature_rows = df["url"].apply(extract_features)
    feature_df = pd.DataFrame(list(feature_rows))[FEATURE_ORDER]
    feature_df["label"] = df["label"].values
    return feature_df


def train_and_compare(feature_df: pd.DataFrame):
    X = feature_df[FEATURE_ORDER].values
    y = feature_df["label"].values

    print("Step 3/6: Splitting into train (80%) / test (20%) sets ...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("Step 4/6: Scaling features (StandardScaler) ...")
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    models = {
        "Random Forest": RandomForestClassifier(
            n_estimators=200, max_depth=15, random_state=42, n_jobs=-1
        ),
        "Decision Tree": DecisionTreeClassifier(max_depth=12, random_state=42),
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Support Vector Machine": SVC(kernel="rbf", probability=True, random_state=42),
        "Naive Bayes": GaussianNB(),
    }

    os.makedirs(CM_DIR, exist_ok=True)
    results = {}
    roc_plot_data = {}

    print("Step 5/6: Training and evaluating each algorithm ...")
    for name, model in models.items():
        t0 = time.time()
        model.fit(X_train_scaled, y_train)
        train_time = time.time() - t0

        y_pred = model.predict(X_test_scaled)
        y_proba = (
            model.predict_proba(X_test_scaled)[:, 1]
            if hasattr(model, "predict_proba")
            else model.decision_function(X_test_scaled)
        )

        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred)
        rec = recall_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred)
        cm = confusion_matrix(y_test, y_pred)
        fpr, tpr, _ = roc_curve(y_test, y_proba)
        roc_auc = auc(fpr, tpr)

        results[name] = {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(roc_auc, 4),
            "train_time_seconds": round(train_time, 3),
            "confusion_matrix": cm.tolist(),
        }
        roc_plot_data[name] = (fpr, tpr, roc_auc)

        # ---- confusion matrix plot ----
        fig, ax = plt.subplots(figsize=(4, 4))
        im = ax.imshow(cm, cmap="Blues")
        ax.set_title(f"{name}\nConfusion Matrix")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Legit", "Phishing"])
        ax.set_yticks([0, 1]); ax.set_yticklabels(["Legit", "Phishing"])
        for i in range(2):
            for j in range(2):
                ax.text(j, i, cm[i, j], ha="center", va="center",
                         color="white" if cm[i, j] > cm.max() / 2 else "black")
        fig.tight_layout()
        safe_name = name.lower().replace(" ", "_")
        fig.savefig(os.path.join(CM_DIR, f"{safe_name}.png"), dpi=120)
        plt.close(fig)

        print(f"  {name:<25} acc={acc:.3f} precision={prec:.3f} "
              f"recall={rec:.3f} f1={f1:.3f} auc={roc_auc:.3f}")

    # ---- combined ROC curve plot ----
    fig, ax = plt.subplots(figsize=(6, 5))
    for name, (fpr, tpr, roc_auc) in roc_plot_data.items():
        ax.plot(fpr, tpr, label=f"{name} (AUC={roc_auc:.3f})")
    ax.plot([0, 1], [0, 1], "k--", linewidth=1)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curves — All Models")
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(MODEL_DIR, "roc_curves.png"), dpi=120)
    plt.close(fig)

    print("Step 6/6: Selecting best model by F1-score and saving artifacts ...")
    best_name = max(results, key=lambda k: results[k]["f1_score"])
    best_model = models[best_name]

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(best_model, os.path.join(MODEL_DIR, "best_model.joblib"))
    joblib.dump(scaler, os.path.join(MODEL_DIR, "scaler.joblib"))

    with open(os.path.join(MODEL_DIR, "feature_order.json"), "w") as f:
        json.dump(FEATURE_ORDER, f, indent=2)

    summary = {
        "best_model": best_name,
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "dataset_size": int(len(feature_df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "results": results,
    }
    with open(os.path.join(MODEL_DIR, "metrics.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\nBest model: {best_name}  (F1-score={results[best_name]['f1_score']})")
    print(f"Saved to {MODEL_DIR}/best_model.joblib")
    return summary


if __name__ == "__main__":
    if not os.path.exists(DATASET_PATH):
        print("Dataset not found — generating it first with generate_dataset.py ...")
        import generate_dataset
        generate_dataset.main()

    feature_df = load_and_clean_data()
    train_and_compare(feature_df)
