"""
app.py
------
The main Flask application. This file wires together:
  - the trained ML model (loaded once at startup, not per-request)
  - the SQLite database (utils/db.py)
  - authentication (Flask-Login)
  - every page/route of the website

Read this file top-to-bottom; it's organized in the order a beginner
would want to understand it: setup -> helpers -> auth routes -> public
pages -> detection -> dashboard -> contact -> admin -> error handlers.
"""

import csv
import io
import json
import os
from datetime import datetime

import joblib
from flask import (
    Flask, render_template, request, redirect, url_for, flash, Response,
    jsonify,
)
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user, login_required,
    current_user,
)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from utils import db
from utils.feature_extraction import extract_features, features_to_vector
from utils.validators import (
    is_valid_url, is_valid_email, is_valid_username, password_strength_errors,
    is_non_empty,
)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config.from_object(Config)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to view that page."
login_manager.login_message_category = "warning"

# Make sure the database file + tables exist before the first request.
os.makedirs("database", exist_ok=True)
db.init_db()

# ---------------------------------------------------------------------------
# Load the trained ML model ONCE at startup (loading it per-request would
# be slow and wasteful). If it's missing, we tell the developer exactly
# what command to run instead of crashing with a confusing traceback.
# ---------------------------------------------------------------------------
MODEL = None
SCALER = None
FEATURE_ORDER = None
METRICS = None

def load_model_artifacts():
    global MODEL, SCALER, FEATURE_ORDER, METRICS
    if not os.path.exists(Config.MODEL_PATH):
        print("\n" + "=" * 70)
        print("  MODEL NOT FOUND")
        print("  Run this command first, then restart the app:")
        print("      python train_model.py")
        print("=" * 70 + "\n")
        return
    MODEL = joblib.load(Config.MODEL_PATH)
    SCALER = joblib.load(Config.SCALER_PATH)
    with open(Config.FEATURE_ORDER_PATH) as f:
        FEATURE_ORDER = json.load(f)
    if os.path.exists(Config.METRICS_PATH):
        with open(Config.METRICS_PATH) as f:
            METRICS = json.load(f)

load_model_artifacts()


# ---------------------------------------------------------------------------
# Flask-Login user object
# ---------------------------------------------------------------------------
class User(UserMixin):
    def __init__(self, row):
        self.id = str(row["id"])
        self.username = row["username"]
        self.email = row["email"]
        self.is_admin = bool(row["is_admin"])


@login_manager.user_loader
def load_user(user_id):
    conn = db.get_connection()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return User(row) if row else None


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------
def predict_url(raw_url: str):
    """Runs the full prediction pipeline for one URL and returns a dict
    ready to hand to the template / JSON response."""
    features = extract_features(raw_url)
    vector = [features_to_vector(features)]
    scaled = SCALER.transform(vector)

    pred = MODEL.predict(scaled)[0]
    proba = MODEL.predict_proba(scaled)[0]  # [P(legit), P(phishing)]
    confidence = round(float(max(proba)) * 100, 2)
    phishing_proba = round(float(proba[1]) * 100, 2)

    label = "Phishing" if pred == 1 else "Legitimate"

    if phishing_proba >= 75:
        risk = "High"
    elif phishing_proba >= 40:
        risk = "Medium"
    else:
        risk = "Low"

    reasons = explain_prediction(features, pred)

    return {
        "url": raw_url,
        "prediction": label,
        "confidence": confidence,
        "phishing_probability": phishing_proba,
        "risk_level": risk,
        "reasons": reasons,
        "model_used": METRICS["best_model"] if METRICS else "Unknown",
    }


def explain_prediction(features: dict, pred: int) -> list:
    """Turns raw feature values into plain-English bullet points so a
    non-technical user understands WHY the model made its call."""
    reasons = []

    if features["has_ip_address"]:
        reasons.append("The domain is a raw IP address instead of a normal domain name — a very common phishing trick.")
    if features["has_https"] == 0:
        reasons.append("The site does not use HTTPS (no secure padlock).")
    if features["is_shortened"]:
        reasons.append("The URL uses a link-shortening service, which hides the real destination.")
    if features["suspicious_word_count"] >= 2:
        reasons.append(f"The URL contains {features['suspicious_word_count']} words commonly used in phishing (e.g. 'login', 'verify', 'secure').")
    if features["suspicious_tld"]:
        reasons.append("The domain uses a top-level domain (TLD) that is statistically associated with phishing.")
    if features["subdomain_count"] >= 3:
        reasons.append("The URL has an unusually high number of subdomains, often used to disguise the real domain.")
    if features["abnormal_hyphen_in_domain"]:
        reasons.append("The domain name contains multiple hyphens, a pattern often used to imitate a real brand name.")
    if features["long_url"]:
        reasons.append("The URL is unusually long, which can be used to hide suspicious parts of the address.")
    if features["count_at"] > 0:
        reasons.append("The URL contains an '@' symbol, which browsers can use to hide the true destination.")
    if features["hostname_entropy"] >= 4.0:
        reasons.append("The domain name looks randomly generated (high character entropy).")

    if not reasons:
        if pred == 0:
            reasons.append("The URL structure closely matches patterns typically seen in legitimate websites.")
        else:
            reasons.append("The overall combination of URL features statistically matches known phishing patterns.")

    return reasons


def save_prediction_to_db(result: dict, user_id):
    conn = db.get_connection()
    conn.execute(
        "INSERT INTO prediction_history "
        "(user_id, url, prediction, confidence, risk_level, model_used, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            user_id, result["url"], result["prediction"], result["confidence"],
            result["risk_level"], result["model_used"], db.now_str(),
        ),
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html", metrics=METRICS)


# ---------------------------------------------------------------------------
# Phishing detection
# ---------------------------------------------------------------------------
@app.route("/detect", methods=["GET", "POST"])
def detect():
    result = None
    if request.method == "POST":
        raw_url = request.form.get("url", "").strip()

        if MODEL is None:
            flash("The ML model isn't trained yet. Run 'python train_model.py' first.", "danger")
            return render_template("detect.html", result=None)

        if not is_valid_url(raw_url):
            flash("Please enter a valid website URL (e.g. example.com or https://example.com/page).", "danger")
            return render_template("detect.html", result=None, submitted_url=raw_url)

        result = predict_url(raw_url)
        user_id = current_user.id if current_user.is_authenticated else None
        save_prediction_to_db(result, user_id)

    return render_template("detect.html", result=result)


@app.route("/api/predict", methods=["POST"])
def api_predict():
    """A small JSON API endpoint, used by the detect page's JavaScript
    for an AJAX-style experience (no full page reload)."""
    if MODEL is None:
        return jsonify({"error": "Model not trained yet. Run train_model.py."}), 503

    data = request.get_json(silent=True) or {}
    raw_url = (data.get("url") or "").strip()

    if not is_valid_url(raw_url):
        return jsonify({"error": "Invalid URL format."}), 400

    result = predict_url(raw_url)
    user_id = current_user.id if current_user.is_authenticated else None
    save_prediction_to_db(result, user_id)
    return jsonify(result)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        errors = []
        if not is_valid_username(username):
            errors.append("Username must be 3-20 characters: letters, numbers, underscores only.")
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")
        errors.extend(password_strength_errors(password))
        if password != confirm:
            errors.append("Passwords do not match.")

        conn = db.get_connection()
        if not errors:
            existing = conn.execute(
                "SELECT id FROM users WHERE username = ? OR email = ?", (username, email)
            ).fetchone()
            if existing:
                errors.append("That username or email is already registered.")

        if errors:
            conn.close()
            for e in errors:
                flash(e, "danger")
            return render_template("register.html")

        conn.execute(
            "INSERT INTO users (username, email, password_hash, is_admin, created_at) "
            "VALUES (?, ?, ?, 0, ?)",
            (username, email, generate_password_hash(password), db.now_str()),
        )
        conn.commit()
        conn.close()
        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        identifier = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = db.get_connection()
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?", (identifier, identifier)
        ).fetchone()
        conn.close()

        if row and check_password_hash(row["password_hash"], password):
            login_user(User(row))
            flash(f"Welcome back, {row['username']}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard"))

        flash("Invalid username/email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Dashboard (per-user prediction history)
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    search = request.args.get("search", "").strip()
    result_filter = request.args.get("filter", "all")

    query = "SELECT * FROM prediction_history WHERE user_id = ?"
    params = [current_user.id]

    if search:
        query += " AND url LIKE ?"
        params.append(f"%{search}%")
    if result_filter in ("Phishing", "Legitimate"):
        query += " AND prediction = ?"
        params.append(result_filter)

    query += " ORDER BY created_at DESC"

    conn = db.get_connection()
    rows = conn.execute(query, params).fetchall()

    stats = conn.execute(
        "SELECT "
        "COUNT(*) as total, "
        "SUM(CASE WHEN prediction='Phishing' THEN 1 ELSE 0 END) as phishing_count, "
        "SUM(CASE WHEN prediction='Legitimate' THEN 1 ELSE 0 END) as legit_count "
        "FROM prediction_history WHERE user_id = ?",
        (current_user.id,),
    ).fetchone()
    conn.close()

    return render_template(
        "dashboard.html", history=rows, stats=stats,
        search=search, result_filter=result_filter,
    )


@app.route("/dashboard/delete/<int:record_id>", methods=["POST"])
@login_required
def delete_prediction(record_id):
    conn = db.get_connection()
    conn.execute(
        "DELETE FROM prediction_history WHERE id = ? AND user_id = ?",
        (record_id, current_user.id),
    )
    conn.commit()
    conn.close()
    flash("Record deleted.", "info")
    return redirect(url_for("dashboard"))


@app.route("/dashboard/export")
@login_required
def export_history():
    conn = db.get_connection()
    rows = conn.execute(
        "SELECT url, prediction, confidence, risk_level, model_used, created_at "
        "FROM prediction_history WHERE user_id = ? ORDER BY created_at DESC",
        (current_user.id,),
    ).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["URL", "Prediction", "Confidence (%)", "Risk Level", "Model Used", "Checked At"])
    for r in rows:
        writer.writerow([r["url"], r["prediction"], r["confidence"], r["risk_level"], r["model_used"], r["created_at"]])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=prediction_history.csv"},
    )


# ---------------------------------------------------------------------------
# Contact page
# ---------------------------------------------------------------------------
@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()

        errors = []
        if not is_non_empty(name, 100):
            errors.append("Please enter your name.")
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")
        if not is_non_empty(subject, 150):
            errors.append("Please enter a subject.")
        if not is_non_empty(message, 3000):
            errors.append("Please enter a message.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("contact.html", form=request.form)

        conn = db.get_connection()
        conn.execute(
            "INSERT INTO contact_messages (name, email, subject, message, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (name, email, subject, message, db.now_str()),
        )
        conn.commit()
        conn.close()
        flash("Your message has been sent! We'll get back to you soon.", "success")
        return redirect(url_for("contact"))

    return render_template("contact.html", form={})


# ---------------------------------------------------------------------------
# Admin panel
# ---------------------------------------------------------------------------
def admin_required(func):
    from functools import wraps

    @wraps(func)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin:
            flash("Admin access only.", "danger")
            return redirect(url_for("dashboard"))
        return func(*args, **kwargs)
    return wrapper


@app.route("/admin")
@admin_required
def admin_panel():
    conn = db.get_connection()
    predictions = conn.execute(
        "SELECT ph.*, u.username FROM prediction_history ph "
        "LEFT JOIN users u ON ph.user_id = u.id ORDER BY ph.created_at DESC LIMIT 200"
    ).fetchall()
    messages = conn.execute(
        "SELECT * FROM contact_messages ORDER BY created_at DESC"
    ).fetchall()

    stats = conn.execute(
        "SELECT "
        "(SELECT COUNT(*) FROM users) as total_users, "
        "(SELECT COUNT(*) FROM prediction_history) as total_predictions, "
        "(SELECT COUNT(*) FROM prediction_history WHERE prediction='Phishing') as total_phishing, "
        "(SELECT COUNT(*) FROM contact_messages) as total_messages"
    ).fetchone()
    conn.close()

    return render_template(
        "admin.html", predictions=predictions, messages=messages,
        stats=stats, metrics=METRICS,
    )


@app.route("/admin/delete_prediction/<int:record_id>", methods=["POST"])
@admin_required
def admin_delete_prediction(record_id):
    conn = db.get_connection()
    conn.execute("DELETE FROM prediction_history WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()
    flash("Prediction record deleted.", "info")
    return redirect(url_for("admin_panel"))


@app.route("/admin/delete_message/<int:record_id>", methods=["POST"])
@admin_required
def admin_delete_message(record_id):
    conn = db.get_connection()
    conn.execute("DELETE FROM contact_messages WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()
    flash("Message deleted.", "info")
    return redirect(url_for("admin_panel"))


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("500.html"), 500


# ---------------------------------------------------------------------------
# Template helper: current year for the footer
# ---------------------------------------------------------------------------
@app.context_processor
def inject_globals():
    return {"current_year": datetime.now().year}


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
