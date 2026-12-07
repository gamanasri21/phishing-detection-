# Signal Lab — Project Documentation

## 1. Abstract
Phishing is one of the most common and effective cyberattacks: a fake website
impersonates a trusted service to steal credentials or financial data.
Because phishing pages are thrown away and rebuilt under new domains almost
daily, static blocklists always lag behind. **Signal Lab** is a full-stack
web application that uses a machine learning model, trained on URL-based
lexical features, to classify a submitted URL as **Legitimate** or
**Phishing** in real time — without ever visiting the target site.

## 2. Problem Statement
Given a website URL, determine whether it is likely to be a phishing
attempt, using only information that can be derived from the URL text
itself (no live page fetch, no paid third-party reputation API), and
present that judgment to a non-technical user with a clear explanation.

## 3. Objectives
- Build a labeled dataset of legitimate and phishing-style URLs.
- Engineer numeric features purely from URL text.
- Train and fairly compare five classic ML algorithms.
- Select and persist the best-performing model.
- Serve real-time predictions through a Flask web application.
- Let users register, log in, and keep a personal history of scans.
- Give administrators a panel to monitor usage and moderate content.

## 4. Features (Summary)
- Modern responsive UI with dark/light mode
- URL phishing detection with confidence score, risk level, and explanation
- User authentication (register/login/logout, hashed passwords, sessions)
- Personal dashboard: search, filter, delete, export to CSV
- Contact form stored in the database
- Admin panel: usage stats, prediction/message moderation, model info
- Custom 404 / 500 error pages
- Five ML algorithms trained and benchmarked; best one auto-selected

## 5. Software Requirements
- Python 3.10+
- pip (Python package manager)
- A modern web browser (Chrome, Firefox, Edge, Safari)
- OS: Windows, macOS, or Linux

## 6. Hardware Requirements
- Any laptop/desktop from the last ~10 years
- Minimum 4 GB RAM (training the models takes well under a minute and a
  few hundred MB of RAM on the bundled dataset size)
- ~200 MB free disk space

## 7. Architecture Diagram
```mermaid
flowchart LR
    subgraph Client [Browser]
        UI[HTML/CSS/JS UI]
    end
    subgraph Server [Flask Application - app.py]
        Routes[Routes / Controllers]
        Auth[Flask-Login Auth]
        Predict[Prediction Service]
    end
    subgraph ML [Machine Learning Layer]
        FE[utils/feature_extraction.py]
        Model[(best_model.joblib)]
        Scaler[(scaler.joblib)]
    end
    subgraph Data [SQLite Database]
        Users[(users)]
        History[(prediction_history)]
        Messages[(contact_messages)]
    end

    UI -- HTTP requests --> Routes
    Routes --> Auth
    Routes --> Predict
    Predict --> FE --> Scaler --> Model
    Model --> Predict
    Routes <--> Users
    Routes <--> History
    Routes <--> Messages
    Routes -- rendered HTML --> UI
```

## 8. Data Flow Diagram (Level 1)
```mermaid
flowchart TD
    A[User submits URL] --> B[Input validation]
    B -->|invalid| B1[Show error message]
    B -->|valid| C[Extract 29 URL features]
    C --> D[Scale features]
    D --> E[Trained model predicts]
    E --> F[Compute confidence + risk level + reasons]
    F --> G[Save record to prediction_history]
    F --> H[Render result to user]
```

## 9. Use Case Diagram
```mermaid
flowchart LR
    Visitor((Visitor))
    Member((Registered User))
    Admin((Admin))

    Visitor --> UC1[View Home/About]
    Visitor --> UC2[Scan a URL]
    Visitor --> UC3[Submit Contact Form]
    Visitor --> UC4[Register / Log in]

    Member --> UC2
    Member --> UC5[View Dashboard]
    Member --> UC6[Search/Filter History]
    Member --> UC7[Delete Own Record]
    Member --> UC8[Export History to CSV]

    Admin --> UC9[View Site Stats]
    Admin --> UC10[Moderate Predictions]
    Admin --> UC11[Moderate Messages]
```

## 10. ER Diagram
```mermaid
erDiagram
    USERS ||--o{ PREDICTION_HISTORY : makes
    USERS {
        int id PK
        string username
        string email
        string password_hash
        int is_admin
        string created_at
    }
    PREDICTION_HISTORY {
        int id PK
        int user_id FK
        string url
        string prediction
        float confidence
        string risk_level
        string model_used
        string created_at
    }
    CONTACT_MESSAGES {
        int id PK
        string name
        string email
        string subject
        string message
        string created_at
    }
```

## 11. Flowchart — Prediction Request
```mermaid
flowchart TD
    Start([User clicks "Scan URL"]) --> Val{URL format valid?}
    Val -- No --> Err[Show validation error] --> End([End])
    Val -- Yes --> Feat[Extract URL features]
    Feat --> Scale[Apply StandardScaler]
    Scale --> Pred[Model predicts class + probability]
    Pred --> Risk[Compute risk level]
    Risk --> Save[(Insert into prediction_history)]
    Save --> Show[Display verdict, confidence, reasons]
    Show --> End
```

## 12. Sequence Diagram — Login
```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant F as Flask Route (/login)
    participant DB as SQLite (users)
    participant FL as Flask-Login

    U->>F: POST username + password
    F->>DB: SELECT * FROM users WHERE username=?
    DB-->>F: user row (with password_hash)
    F->>F: check_password_hash(hash, password)
    alt password matches
        F->>FL: login_user(User)
        FL-->>F: session cookie set
        F-->>U: redirect to /dashboard
    else password mismatch
        F-->>U: flash "Invalid credentials"
    end
```

## 13. Class Diagram (Application Objects)
```mermaid
classDiagram
    class User {
        +id: str
        +username: str
        +email: str
        +is_admin: bool
    }
    class FeatureExtractor {
        +extract_features(url) dict
        +features_to_vector(features) list
    }
    class PredictionService {
        +predict_url(raw_url) dict
        +explain_prediction(features, pred) list
    }
    class Database {
        +get_connection()
        +init_db()
    }
    PredictionService --> FeatureExtractor : uses
    PredictionService --> Database : writes history
    User --> Database : authenticated against
```

## 14. Machine Learning Methodology

### 14.1 Dataset
`dataset/phishing_dataset.csv` is generated by `generate_dataset.py`. It
combines:
- Realistic **legitimate** URLs built from ~70 well-known real domains
  (google.com, wikipedia.org, github.com, banking/government/education
  sites, etc.) with varied paths and query strings.
- **Phishing-style** URLs built from patterns documented in phishing
  research (UCI "Phishing Websites" dataset feature definitions,
  PhishTank writeups): IP-address hosts, brand names glued onto unrelated
  domains, suspicious keywords, URL shorteners, unusual TLDs, `@`-symbol
  tricks, and long obfuscated query strings.
- A "hard" slice on both sides (legitimate URLs that look suspicious,
  phishing URLs that look clean) plus ~1.5% random label noise, so the
  classes realistically overlap instead of being trivially separable.

This keeps the whole project free, offline, and reproducible (fixed
random seed). For production use, swap this generator for a feed of
verified URLs from PhishTank / OpenPhish / your own traffic logs — no
other part of the pipeline needs to change.

### 14.2 Preprocessing
- Drop rows with missing/blank URLs
- Drop duplicate URLs
- Strip whitespace

### 14.3 Feature Engineering (29 features)
All features are computed purely from the URL string — see
`utils/feature_extraction.py`. Categories:
- **Length-based**: URL length, hostname length, path length, query length
- **Character counts**: dots, hyphens, `@`, `?`, `%`, `&`, `=`, `_`,
  digits, letters, slashes
- **Structural flags**: has IP address host, has HTTPS, has port,
  double-slash redirect trick, `www` count
- **Domain-based**: subdomain count, abnormal hyphen count, suspicious TLD
- **Content-based**: suspicious keyword count, is a known shortener
- **Statistical**: digit ratio, hostname character entropy, hex-encoding presence

### 14.4 Models Trained
| Model | Notes |
|---|---|
| Random Forest | Ensemble of decision trees, generally strong on tabular data |
| Decision Tree | Simple, interpretable baseline |
| Logistic Regression | Linear baseline, fast and interpretable |
| Support Vector Machine (RBF kernel) | Good at complex decision boundaries |
| Naive Bayes (Gaussian) | Fast probabilistic baseline |

### 14.5 Evaluation
Each model is scored on a held-out 20% test split using **accuracy,
precision, recall, F1-score, confusion matrix, and ROC-AUC**. The model
with the highest F1-score is selected and saved (`model/best_model.joblib`).
Run `python train_model.py` to regenerate; results are written to
`model/metrics.json`, confusion matrix images to
`model/confusion_matrices/`, and a combined ROC curve to
`model/roc_curves.png`.

## 15. Testing
Manual and automated checks performed during development:
- **Unit-level**: `utils/feature_extraction.py` verified to return the
  full, correctly-ordered feature vector for both scheme-prefixed and
  bare URLs.
- **Route smoke tests**: every page (`/`, `/about`, `/detect`,
  `/contact`, `/login`, `/register`, `/dashboard`, `/admin`) returns
  HTTP 200 for an authenticated/unauthenticated user as appropriate.
- **End-to-end flow**: register → login → submit a known phishing-style
  URL → verify "Phishing" verdict → submit a known legitimate-style URL
  → verify "Legitimate" verdict → view dashboard → export CSV → log out.
- **Validation tests**: malformed URLs, empty form fields, mismatched
  passwords, weak passwords, and duplicate usernames/emails all produce
  a friendly flashed error instead of a crash.
- **Admin isolation**: a non-admin account is redirected away from
  `/admin`.
- **Error pages**: a nonexistent route returns the custom 404 page.

## 16. Future Scope
- Add a browser extension that calls the `/api/predict` endpoint automatically
- Periodically retrain on live PhishTank/OpenPhish feeds
- Add explainability visuals (e.g. feature importance bar chart per prediction)
- Rate-limit the public API endpoint
- Add two-factor authentication for the admin account
- Support bulk URL scanning (CSV upload)

## 17. References
- Mohammad, R. M., Thabtah, F., McCluskey, L. — *Phishing Websites Dataset*, UCI Machine Learning Repository
- PhishTank — https://www.phishtank.com
- OpenPhish — https://openphish.com
- scikit-learn documentation — https://scikit-learn.org
- Flask documentation — https://flask.palletsprojects.com
