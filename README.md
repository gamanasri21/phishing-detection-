# 🛡️ Signal Lab — Phishing Website Detection Using Machine Learning

A complete, production-style web application that detects whether a website
URL is likely **phishing** or **legitimate**, using a machine learning model
trained on URL-based features. Built with Flask, scikit-learn, SQLite, and
plain HTML/CSS/JavaScript — **no paid APIs required**.

This README assumes **zero prior experience**. Follow it top to bottom.

---

## Table of Contents
1. [What you're building](#what-youre-building)
2. [Install Python](#1-install-python)
3. [Install VS Code](#2-install-vs-code-optional-but-recommended)
4. [Get the project onto your computer](#3-get-the-project-onto-your-computer)
5. [Create a virtual environment](#4-create-a-virtual-environment)
6. [Install dependencies](#5-install-dependencies)
7. [Generate the dataset](#6-generate-the-dataset)
8. [Train the model](#7-train-the-machine-learning-model)
9. [Run the web application](#8-run-the-flask-application)
10. [Open the website](#9-open-the-website)
11. [Test every feature](#10-test-every-feature)
12. [Project structure explained](#project-structure-explained)
13. [Common errors & solutions](#common-errors--solutions)
14. [Going to production](#going-to-production)

---

## What you're building
A website where anyone can paste a URL and instantly see whether it looks
like a phishing site, with a confidence score and plain-English reasons.
Registered users get a personal history dashboard; an admin account can see
site-wide statistics and moderate content.

---

## 1. Install Python

1. Go to **https://www.python.org/downloads/**
2. Click the big yellow "Download Python 3.x.x" button.
3. Run the installer.
   - **Windows**: on the very first install screen, **check the box that
     says "Add python.exe to PATH"** before clicking Install. This step is
     the #1 thing beginners forget, and it causes the "python is not
     recognized" error later.
   - **macOS**: run the downloaded `.pkg` file and click through the
     installer.
4. Verify it worked. Open a terminal (see below) and type:
   ```bash
   python --version
   ```
   You should see something like `Python 3.11.5`. If you get an error on
   Windows, try `py --version` instead — some Windows installs use `py` as
   the launcher command.

**How to open a terminal:**
- **Windows**: Press the Start key, type `cmd`, press Enter (or use
  "Terminal" / "PowerShell").
- **macOS**: Press `Cmd + Space`, type `Terminal`, press Enter.
- **Linux**: Press `Ctrl + Alt + T`.

---

## 2. Install VS Code (optional but recommended)

1. Go to **https://code.visualstudio.com/**
2. Download and install it for your OS.
3. Open VS Code, click **File → Open Folder**, and select the
   `phishing-detector` project folder once you have it (step 3 below).
4. VS Code has a built-in terminal: **Terminal → New Terminal**. You can run
   every command in this guide from there instead of a separate terminal
   window.

---

## 3. Get the project onto your computer

You already have the project folder (`phishing-detector/`) — everything
in this guide assumes your terminal is **inside that folder**. Navigate
into it:

```bash
cd path/to/phishing-detector
```

(Replace `path/to/` with wherever you saved/extracted the folder. On
Windows this might look like `cd C:\Users\YourName\Downloads\phishing-detector`.)

If you'd like this project under Git version control (optional):
```bash
git init
git add .
git commit -m "Initial commit: Signal Lab phishing detector"
```

---

## 4. Create a virtual environment

A virtual environment is an isolated Python "sandbox" for this project, so
its dependencies don't clash with other Python projects on your computer.

```bash
python -m venv venv
```

Now **activate** it (you must do this every time you open a new terminal
to work on this project):

- **Windows (cmd)**: `venv\Scripts\activate`
- **Windows (PowerShell)**: `venv\Scripts\Activate.ps1`
- **macOS / Linux**: `source venv/bin/activate`

You'll know it worked because your terminal prompt now starts with
`(venv)`.

---

## 5. Install dependencies

With the virtual environment active:

```bash
pip install -r requirements.txt
```

This installs Flask (the web framework), scikit-learn (machine learning),
pandas (data handling), joblib (saving/loading the trained model),
matplotlib (charts), Flask-Login (authentication), and Werkzeug (password
hashing). It may take a minute or two.

---

## 6. Generate the dataset

```bash
python generate_dataset.py
```

This creates `dataset/phishing_dataset.csv` — thousands of labeled example
URLs (legitimate and phishing-style) that the model will learn from. See
`docs/DOCUMENTATION.md` section 14.1 for exactly how this dataset is built
and why.

---

## 7. Train the machine learning model

```bash
python train_model.py
```

This will:
- Load and clean the dataset
- Turn every URL into 29 numeric features
- Train **5 algorithms**: Random Forest, Decision Tree, Logistic
  Regression, SVM, and Naive Bayes
- Print each model's accuracy/precision/recall/F1/AUC to your terminal
- Save the best one to `model/best_model.joblib`
- Save confusion matrix images to `model/confusion_matrices/`
- Save a combined ROC curve chart to `model/roc_curves.png`

This takes well under a minute on a normal laptop.

---

## 8. Run the Flask application

```bash
python app.py
```

You should see something like:
```
* Running on http://127.0.0.1:5000
```

Leave this terminal window open — it's your running web server. Press
`Ctrl + C` in that terminal any time you want to stop it.

---

## 9. Open the website

Open your web browser and go to:

```
http://127.0.0.1:5000
```

You should see the Signal Lab home page.

---

## 10. Test every feature

Here's a checklist to confirm everything works:

- [ ] **Home page** loads with the hero section and feature cards
- [ ] **About page** shows the model benchmark numbers
- [ ] **Detect page**: paste `http://192.168.1.1/paypal-login-verify/secure.php`
      → should show a **Phishing** verdict with reasons
- [ ] **Detect page**: paste `https://www.wikipedia.org/wiki/Python` → should
      show a **Legitimate** verdict
- [ ] **Sign up** for a new account
- [ ] **Log in** with that account
- [ ] Scan a couple more URLs while logged in
- [ ] **Dashboard**: see your scan history, try the search box and the
      Phishing/Legitimate filter, delete a record, click "Export CSV"
- [ ] **Contact page**: submit the form, see the success message
- [ ] **Log out**
- [ ] **Log in as admin**: username `admin`, password `Admin@123`
- [ ] **Admin panel**: see site-wide stats, switch between the Predictions
      and Contact Messages tabs, delete a record
- [ ] Visit a made-up URL like `http://127.0.0.1:5000/does-not-exist` → see
      the custom 404 page
- [ ] Toggle **dark/light mode** with the moon/sun icon in the navbar
- [ ] Resize your browser window narrow (or open on your phone) to confirm
      the responsive layout and mobile menu (☰) work

> ⚠️ **Security note**: the built-in admin account (`admin` /
> `Admin@123`) is created automatically the first time you run the app, so
> you have something to log into the Admin Panel with. If you deploy this
> anywhere other than your own laptop, log in and change that password
> immediately (or edit `utils/db.py` to remove the auto-created account).

---

## Project structure explained

```
phishing-detector/
├── app.py                      # Main Flask app: every route/page lives here
├── config.py                   # App settings (secret key, file paths)
├── generate_dataset.py         # Builds dataset/phishing_dataset.csv
├── train_model.py              # Trains & compares all 5 ML models
├── requirements.txt            # Python packages this project needs
├── README.md                   # You are here
├── .gitignore                  # Files Git should not track
│
├── dataset/
│   └── phishing_dataset.csv    # Generated training data (url,label)
│
├── model/                      # Created by train_model.py
│   ├── best_model.joblib       # The winning trained classifier
│   ├── scaler.joblib           # Fitted StandardScaler (must match model)
│   ├── feature_order.json      # Exact column order the model expects
│   ├── metrics.json            # Accuracy/precision/recall/F1/AUC per model
│   ├── roc_curves.png          # Combined ROC curve chart
│   └── confusion_matrices/*.png
│
├── database/
│   └── app.db                  # SQLite database (created on first run)
│
├── utils/
│   ├── feature_extraction.py   # Turns a URL string into ML features
│   ├── db.py                   # SQLite connection + schema + admin seed
│   └── validators.py           # URL/email/password/form validation
│
├── templates/                  # HTML pages (Jinja2 templates)
│   ├── base.html                (navbar, footer, flash messages — every
│   │                              page extends this)
│   ├── index.html               (home)
│   ├── about.html
│   ├── detect.html
│   ├── dashboard.html
│   ├── contact.html
│   ├── admin.html
│   ├── login.html
│   ├── register.html
│   ├── 404.html
│   └── 500.html
│
├── static/
│   ├── css/style.css            # All styling, incl. dark/light theme
│   ├── js/main.js               # Theme toggle, AJAX detect form, tabs
│   └── images/                  # (empty — add your own screenshots here)
│
├── screenshots/                 # Put your own UI screenshots here for docs
└── docs/
    └── DOCUMENTATION.md         # Full write-up: problem statement,
                                  # objectives, all UML/DFD diagrams,
                                  # ML methodology, testing, future scope
```

### What each Python file actually does
- **`utils/feature_extraction.py`** — the single place that converts a URL
  string into 29 numbers. Used by the dataset generator, the trainer, AND
  the live app, so training and prediction always speak the same
  "language."
- **`generate_dataset.py`** — builds a realistic labeled dataset entirely
  offline (see docs for why real live phishing URLs aren't shipped in the
  repo).
- **`train_model.py`** — the full ML pipeline: clean data → engineer
  features → split → scale → train 5 models → evaluate → save the best one.
- **`app.py`** — the Flask web server. Loads the trained model once at
  startup, defines every page/route, handles login sessions, saves
  predictions and messages to SQLite.
- **`utils/db.py`** — creates the SQLite tables and a default admin account.
- **`utils/validators.py`** — checks user input (URLs, emails, passwords)
  before it's trusted anywhere else in the app.

---

## Common errors & solutions

| Error you see | What it means | Fix |
|---|---|---|
| `'python' is not recognized as an internal or external command` | Python isn't on your PATH | Reinstall Python and check "Add python.exe to PATH", or use `py` instead of `python` |
| `ModuleNotFoundError: No module named 'flask'` | Dependencies aren't installed, or your virtual environment isn't active | Run `pip install -r requirements.txt` again, and make sure you see `(venv)` in your prompt |
| `MODEL NOT FOUND` message in the terminal, or predictions error out | You haven't trained the model yet | Run `python train_model.py`, then restart `python app.py` |
| `sqlite3.OperationalError: unable to open database file` | The `database/` folder is missing | Run `mkdir database` (the app also creates this automatically on startup, so this is rare) |
| Port 5000 already in use | Another program (often macOS AirPlay Receiver) is using port 5000 | Either close that program, or run `app.py` on a different port: edit the last line of `app.py` to `app.run(debug=True, port=5050)` |
| Page shows no styling at all | The Flask static folder isn't being found (unlikely if you didn't move files) | Make sure the `static/` folder is still directly inside `phishing-detector/`, not nested elsewhere |
| Login page says "Invalid username/email or password" for admin | The admin account only auto-creates itself the **first time** `app.py` runs against a fresh `database/app.db` | Delete `database/app.db` and restart `python app.py` to recreate it |
| Changes to a `.py` file don't show up | The Flask dev server needs a restart (or has debug/reload issues) | Stop the server with `Ctrl+C` and run `python app.py` again |
| `pip install` fails with a permissions error | You're installing outside a virtual environment on a locked-down system | Make sure `venv` is activated (see step 4); avoid `sudo pip install` |

---

## Going to production

This project runs great locally for learning and portfolio purposes. If
you ever deploy it publicly:
1. Set a strong, random `SECRET_KEY` via an environment variable instead
   of the default in `config.py`.
2. Change the default admin password immediately after first login.
3. Run behind a real WSGI server (e.g. `gunicorn app:app`) instead of
   Flask's built-in dev server, and set `debug=False`.
4. Put it behind HTTPS (e.g. via a reverse proxy like Nginx + Let's
   Encrypt).
5. Consider swapping SQLite for PostgreSQL if you expect concurrent
   traffic at scale.

---

Built for learning. See `docs/DOCUMENTATION.md` for the full technical
write-up (architecture diagrams, ML methodology, testing).
