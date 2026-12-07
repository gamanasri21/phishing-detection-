"""
generate_dataset.py
--------------------
Builds dataset/phishing_dataset.csv — the data our model trains on.

WHERE DOES THE DATA COME FROM?
Real phishing URLs go stale within days (sites get taken down), so
shipping a fixed CSV of "live" phishing URLs would be broken the moment
you download this project. Instead, this script PROGRAMMATICALLY builds
a large, realistic dataset by:

  1. Taking ~140 real, well-known legitimate domains (google.com,
     wikipedia.org, github.com, your bank's public domain style, etc.)
     and generating varied, realistic-looking legitimate URLs from them
     (different paths, query strings, subdomains — the way real traffic
     looks).
  2. Generating phishing-style URLs using the well-documented URL
     patterns published in phishing research (UCI "Phishing Websites"
     dataset feature paper, PhishTank writeups): IP-address hosts,
     excessive subdomains, brand names stitched onto unrelated domains,
     suspicious keywords ("verify", "secure-login", "account-update"),
     URL shorteners, unusual TLDs, and long obfuscated query strings.
  3. Adding random noise/variation to both classes so the classes
     realistically overlap a bit (the way real-world data does) instead
     of being trivially/perfectly separable.

This keeps the project 100% free, runs fully offline, and is reproducible
(fixed random seed) — perfect for learning. For a production system you
would swap this script for a feed from PhishTank / OpenPhish / your own
verified traffic logs, but the REST OF THE PROJECT (feature extraction,
training, Flask app) would not need to change at all.

Run:  python generate_dataset.py
Output: dataset/phishing_dataset.csv  (columns: url,label  where label is
        1 = phishing, 0 = legitimate)
"""

import csv
import os
import random

random.seed(42)  # reproducible dataset every time this script runs

LEGIT_DOMAINS = [
    "google.com", "youtube.com", "wikipedia.org", "amazon.com", "github.com",
    "stackoverflow.com", "microsoft.com", "apple.com", "linkedin.com",
    "reddit.com", "netflix.com", "spotify.com", "twitter.com", "instagram.com",
    "nytimes.com", "bbc.com", "cnn.com", "who.int", "un.org", "python.org",
    "mozilla.org", "wordpress.com", "adobe.com", "salesforce.com", "dropbox.com",
    "zoom.us", "slack.com", "shopify.com", "airbnb.com", "booking.com",
    "expedia.com", "walmart.com", "target.com", "ebay.com", "etsy.com",
    "paypal.com", "chase.com", "wellsfargo.com", "bankofamerica.com",
    "hdfcbank.com", "icicibank.com", "sbi.co.in", "irctc.co.in", "gov.uk",
    "usa.gov", "europa.eu", "harvard.edu", "mit.edu", "stanford.edu",
    "coursera.org", "udemy.com", "khanacademy.org", "medium.com", "quora.com",
    "pinterest.com", "tumblr.com", "vimeo.com", "twitch.tv", "discord.com",
    "wikipedia.org", "nasa.gov", "ibm.com", "oracle.com", "intel.com",
    "samsung.com", "sony.com", "nike.com", "adidas.com", "flipkart.com",
    "myntra.com", "zomato.com", "swiggy.com", "uber.com", "ola.com",
]

LEGIT_PATHS = [
    "", "/", "/about", "/products", "/search", "/help", "/account/settings",
    "/blog/2025/summer-update", "/news/world", "/watch", "/user/profile",
    "/docs/getting-started", "/pricing", "/contact-us", "/careers",
    "/support/faq", "/cart", "/orders", "/signin", "/download",
]

LEGIT_QUERY_KEYS = ["q", "id", "ref", "page", "lang", "utm_source", "sort"]

BRANDS_FOR_PHISHING = [
    "paypal", "amazon", "apple", "netflix", "microsoft", "google", "facebook",
    "instagram", "bankofamerica", "chase", "wellsfargo", "hdfcbank", "icici",
    "irctc", "outlook", "gmail", "dropbox", "linkedin", "ebay", "steam",
]

SUSPICIOUS_KEYWORDS = [
    "login", "verify", "secure", "account", "update", "confirm", "signin",
    "banking", "password", "unlock", "billing", "alert", "security",
    "support", "wallet", "invoice",
]

WEIRD_TLDS = ["xyz", "top", "click", "gq", "tk", "work", "loan", "men",
              "review", "kim", "country", "cricket", "party", "link"]

RANDOM_TLDS_NORMAL = ["com", "net", "org", "info", "co"]


def _rand_token(n=None):
    n = n or random.randint(4, 10)
    return "".join(random.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(n))


def make_legit_url():
    domain = random.choice(LEGIT_DOMAINS)
    use_www = random.random() < 0.4
    host = f"www.{domain}" if use_www else domain
    path = random.choice(LEGIT_PATHS)
    scheme = "https"  # legitimate sites overwhelmingly use https today
    url = f"{scheme}://{host}{path}"
    if random.random() < 0.35:
        key = random.choice(LEGIT_QUERY_KEYS)
        url += f"?{key}={_rand_token(5)}"
    return url


def make_phishing_url():
    style = random.choice(["ip", "subdomain_stuff", "lookalike", "shortener", "weird_tld_path"])
    brand = random.choice(BRANDS_FOR_PHISHING)
    keyword = random.choice(SUSPICIOUS_KEYWORDS)

    if style == "ip":
        ip = ".".join(str(random.randint(1, 254)) for _ in range(4))
        url = f"http://{ip}/{brand}-{keyword}/{_rand_token()}"

    elif style == "subdomain_stuff":
        # brand name buried as a fake subdomain of an unrelated domain
        sub = f"{brand}-{keyword}"
        junk = _rand_token(6)
        url = f"http://{sub}.{junk}.{random.choice(WEIRD_TLDS)}/{keyword}.php"

    elif style == "lookalike":
        # brand name with extra hyphenated words, on a suspicious tld
        url = f"http://{brand}-{keyword}-{_rand_token(4)}.{random.choice(WEIRD_TLDS)}/{keyword}"

    elif style == "shortener":
        from utils.feature_extraction import SHORTENER_DOMAINS
        short = random.choice(list(SHORTENER_DOMAINS))
        url = f"http://{short}/{_rand_token(7)}"

    else:  # weird_tld_path
        url = (
            f"http://{brand}{_rand_token(3)}.{random.choice(WEIRD_TLDS)}"
            f"/{keyword}/{keyword}.php?session={_rand_token(10)}&id={_rand_token(6)}"
        )

    # occasionally add extra noise typical of obfuscated phishing links
    if random.random() < 0.3:
        url += f"&redirect={_rand_token(8)}"
    if random.random() < 0.2:
        url = url.replace("http://", "http://" + _rand_token(3) + "@")  # user-info @ trick
    return url


def make_hard_legit_url():
    """Legitimate URLs deliberately built to LOOK a bit suspicious (long
    query strings, subdomains, hyphens, verify/login wording) so the
    model has to learn more than one shallow rule. Mirrors how real
    banking / SSO login pages look in the wild."""
    domain = random.choice(LEGIT_DOMAINS)
    sub = random.choice(["accounts", "secure", "login", "id", "auth"])
    path = random.choice(["/signin", "/verify", "/oauth/authorize", "/account/update"])
    url = f"https://{sub}.{domain}{path}?continue={_rand_token(10)}&client_id={_rand_token(8)}"
    return url


def make_hard_phishing_url():
    """Phishing URLs that mimic legitimate patterns fairly closely
    (https, common TLD, short-ish) so they're NOT trivially separable
    from the easy legit examples — closer to real-world lookalike-domain
    phishing (e.g. 'paypa1-security.com')."""
    brand = random.choice(BRANDS_FOR_PHISHING)
    keyword = random.choice(SUSPICIOUS_KEYWORDS)
    tld = random.choice(RANDOM_TLDS_NORMAL)  # common TLD, not a weird one
    scheme = "https" if random.random() < 0.6 else "http"
    variant = random.choice([
        f"{brand}{keyword}.{tld}",
        f"{brand}-{keyword}.{tld}",
        f"{brand}.{keyword}-{_rand_token(3)}.{tld}",
    ])
    url = f"{scheme}://{variant}/{keyword}"
    if random.random() < 0.4:
        url += f"?id={_rand_token(6)}"
    return url


def build_dataset(n_per_class=3500):
    rows = []
    for _ in range(n_per_class):
        rows.append((make_legit_url(), 0))
    for _ in range(n_per_class):
        rows.append((make_phishing_url(), 1))

    # "Hard" examples on both sides so the classes genuinely overlap a
    # little, the way real-world data does. Without this, URL-lexical
    # features make phishing detection an unrealistically easy problem
    # and every algorithm scores ~100%, which teaches the wrong lesson.
    for _ in range(int(n_per_class * 0.25)):
        rows.append((make_hard_legit_url(), 0))
    for _ in range(int(n_per_class * 0.25)):
        rows.append((make_hard_phishing_url(), 1))

    random.shuffle(rows)

    # Simulate a small amount of real-world label noise (~1.5%) — even
    # curated security datasets have occasional mislabeled entries.
    noisy_rows = []
    for url, label in rows:
        if random.random() < 0.015:
            label = 1 - label
        noisy_rows.append((url, label))
    return noisy_rows


def main():
    os.makedirs("dataset", exist_ok=True)
    rows = build_dataset()
    out_path = os.path.join("dataset", "phishing_dataset.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url", "label"])
        writer.writerows(rows)

    n_phish = sum(1 for _, label in rows if label == 1)
    n_legit = len(rows) - n_phish
    print(f"Dataset written to {out_path}")
    print(f"Total rows: {len(rows)}  |  Legitimate: {n_legit}  |  Phishing: {n_phish}")


if __name__ == "__main__":
    main()
