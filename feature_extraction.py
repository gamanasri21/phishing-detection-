"""
utils/feature_extraction.py
----------------------------
This is the SINGLE SOURCE OF TRUTH for turning a raw URL string into the
numeric features our machine learning model understands.

WHY THIS FILE MATTERS:
The exact same function (extract_features) is used in THREE places:
  1. generate_dataset.py   -> builds the training dataset
  2. train_model.py        -> trains the model on those features
  3. app.py                -> extracts features from a URL a real user types in

If these three used different logic, the model would be trained on one
"language" of features but asked questions in a different "language" at
prediction time. Keeping it in one shared file guarantees consistency.

All features are computed ONLY from the URL text itself (no live network
request to the website is made). This keeps the app fast, free, and safe
(we never have to visit a possibly-malicious site to classify it).
"""

import re
import math
from urllib.parse import urlparse

# A short, well-known list of URL shortener domains. Phishers love these
# because they hide the real destination.
SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "adf.ly", "shorte.st", "cutt.ly", "rebrand.ly", "tiny.cc", "rb.gy",
}

# Words that show up disproportionately often in phishing URLs because
# attackers try to sound urgent / official / financial.
SUSPICIOUS_WORDS = [
    "login", "signin", "verify", "account", "update", "secure", "banking",
    "confirm", "password", "webscr", "ebayisapi", "paypal", "suspend",
    "billing", "alert", "invoice", "unlock", "wallet", "security", "support",
]

# TLDs that are cheap / free and are statistically over-represented in
# phishing campaigns (this is a simplification for teaching purposes, not
# a claim that every site on these TLDs is malicious).
SUSPICIOUS_TLDS = {
    "zip", "review", "country", "kim", "cricket", "science", "work", "party",
    "gq", "link", "xyz", "top", "click", "loan", "men", "date", "racing",
}

IP_PATTERN = re.compile(
    r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}"
    r"(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
)


def _shannon_entropy(s: str) -> float:
    """Measures how 'random looking' a string is. Random/auto-generated
    phishing subdomains tend to have higher entropy than normal words."""
    if not s:
        return 0.0
    probs = [s.count(c) / len(s) for c in set(s)]
    return -sum(p * math.log2(p) for p in probs)


def _get_domain(url: str) -> str:
    parsed = urlparse(url)
    return parsed.netloc or parsed.path.split("/")[0]


def extract_features(raw_url: str) -> dict:
    """
    Take a raw URL string typed by a user and return a dict of numeric
    features. Every value is a plain int or float so it can be fed
    straight into scikit-learn (after column ordering, see FEATURE_ORDER).
    """
    url = raw_url.strip()

    # Make sure urlparse can find a scheme/host even if the user typed the
    # URL without "http(s)://" in front of it (very common for beginners).
    working_url = url if re.match(r"^[a-zA-Z]+://", url) else "http://" + url

    parsed = urlparse(working_url)
    hostname = parsed.hostname or ""
    domain = _get_domain(working_url)
    path = parsed.path or ""
    query = parsed.query or ""

    labels = hostname.split(".") if hostname else []
    # crude TLD guess = last label
    tld = labels[-1].lower() if labels else ""

    subdomain_count = max(len(labels) - 2, 0) if len(labels) > 2 else 0

    features = {
        "url_length": len(url),
        "hostname_length": len(hostname),
        "path_length": len(path),
        "count_dots": url.count("."),
        "count_hyphens": url.count("-"),
        "count_at": url.count("@"),
        "count_question_mark": url.count("?"),
        "count_percent": url.count("%"),
        "count_ampersand": url.count("&"),
        "count_equals": url.count("="),
        "count_underscore": url.count("_"),
        "count_digits": sum(c.isdigit() for c in url),
        "count_letters": sum(c.isalpha() for c in url),
        "count_slashes": url.count("/"),
        "count_www": url.lower().count("www"),
        "count_double_slash_redirect": 1 if working_url.count("//") > 1 else 0,
        "has_ip_address": 1 if IP_PATTERN.match(hostname) else 0,
        "has_https": 1 if parsed.scheme == "https" else 0,
        "has_port": 1 if parsed.port else 0,
        "subdomain_count": subdomain_count,
        "is_shortened": 1 if domain.lower() in SHORTENER_DOMAINS else 0,
        "suspicious_word_count": sum(
            1 for w in SUSPICIOUS_WORDS if w in url.lower()
        ),
        "suspicious_tld": 1 if tld in SUSPICIOUS_TLDS else 0,
        "digit_ratio": (sum(c.isdigit() for c in url) / len(url)) if url else 0,
        "hostname_entropy": round(_shannon_entropy(hostname), 3),
        "has_hex_chars": 1 if re.search(r"%[0-9a-fA-F]{2}", url) else 0,
        "abnormal_hyphen_in_domain": 1 if domain.count("-") >= 2 else 0,
        "query_length": len(query),
        "long_url": 1 if len(url) >= 75 else 0,
    }
    return features


# The fixed column order the model was trained on. train_model.py writes
# this same list out to model/feature_order.json so app.py can load it
# without duplicating the list by hand and risking a typo/mismatch.
FEATURE_ORDER = [
    "url_length", "hostname_length", "path_length", "count_dots",
    "count_hyphens", "count_at", "count_question_mark", "count_percent",
    "count_ampersand", "count_equals", "count_underscore", "count_digits",
    "count_letters", "count_slashes", "count_www",
    "count_double_slash_redirect", "has_ip_address", "has_https",
    "has_port", "subdomain_count", "is_shortened", "suspicious_word_count",
    "suspicious_tld", "digit_ratio", "hostname_entropy", "has_hex_chars",
    "abnormal_hyphen_in_domain", "query_length", "long_url",
]


def features_to_vector(features: dict) -> list:
    """Convert a features dict into an ordered list matching FEATURE_ORDER."""
    return [features[col] for col in FEATURE_ORDER]
