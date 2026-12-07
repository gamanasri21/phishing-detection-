/* =====================================================================
   main.js
   Small, dependency-free JavaScript. No frameworks needed for a site
   this size — keeping it plain makes it easy for a beginner to read.
   ===================================================================== */

// ---------------------------------------------------------------------
// Dark / Light mode
// ---------------------------------------------------------------------
(function initTheme() {
  const saved = localStorage.getItem("theme");
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const theme = saved || (prefersDark ? "dark" : "light");
  document.documentElement.setAttribute("data-theme", theme);
})();

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme");
  const next = current === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("theme", next);
  const btn = document.getElementById("themeToggleBtn");
  if (btn) btn.textContent = next === "dark" ? "☀️" : "🌙";
}

document.addEventListener("DOMContentLoaded", () => {
  const btn = document.getElementById("themeToggleBtn");
  if (btn) {
    btn.textContent = document.documentElement.getAttribute("data-theme") === "dark" ? "☀️" : "🌙";
    btn.addEventListener("click", toggleTheme);
  }

  // Mobile nav burger
  const burger = document.getElementById("navBurger");
  const links = document.getElementById("navLinks");
  if (burger && links) {
    burger.addEventListener("click", () => links.classList.toggle("open"));
  }

  // Auto-dismiss flash alerts after 6s + manual close button
  document.querySelectorAll(".alert").forEach((alert) => {
    const closeBtn = alert.querySelector(".alert-close");
    if (closeBtn) closeBtn.addEventListener("click", () => alert.remove());
    setTimeout(() => alert.remove(), 6000);
  });

  initDetectForm();
  initTabs();
  initContactValidation();
  initRegisterValidation();
});

// ---------------------------------------------------------------------
// Phishing detection form (AJAX so the result appears without a full
// page reload, with a loading spinner on the button)
// ---------------------------------------------------------------------
function initDetectForm() {
  const form = document.getElementById("detectForm");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = document.getElementById("urlInput");
    const errorEl = document.getElementById("urlError");
    const url = input.value.trim();

    errorEl.textContent = "";
    input.classList.remove("invalid");

    const urlPattern = /^(https?:\/\/)?([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(:\d+)?(\/[^\s]*)?$/;
    if (!url || !urlPattern.test(url)) {
      errorEl.textContent = "Please enter a valid URL, e.g. example.com or https://example.com/page";
      input.classList.add("invalid");
      input.focus();
      return;
    }

    const btn = document.getElementById("detectBtn");
    btn.classList.add("loading");
    btn.disabled = true;

    try {
      const res = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      const data = await res.json();

      if (!res.ok) {
        errorEl.textContent = data.error || "Something went wrong. Please try again.";
        input.classList.add("invalid");
      } else {
        renderResult(data);
      }
    } catch (err) {
      errorEl.textContent = "Network error — please check your connection and try again.";
    } finally {
      btn.classList.remove("loading");
      btn.disabled = false;
    }
  });
}

function renderResult(data) {
  const container = document.getElementById("resultContainer");
  const isPhishing = data.prediction === "Phishing";

  const reasonsHtml = data.reasons
    .map((r) => `<li>${escapeHtml(r)}</li>`)
    .join("");

  container.innerHTML = `
    <div class="result-card">
      <div class="result-header">
        <div>
          <div class="field-hint mb-0">RESULT FOR</div>
          <div class="url-text" style="font-size:0.95rem; word-break:break-all;">${escapeHtml(data.url)}</div>
        </div>
        <span class="verdict-pill ${isPhishing ? "verdict-phish" : "verdict-legit"}">
          ${isPhishing ? "⚠️ Phishing" : "✅ Legitimate"}
        </span>
      </div>

      <div class="result-meta">
        <div class="meta-box">
          <div class="label">Confidence</div>
          <div class="value">${data.confidence}%</div>
        </div>
        <div class="meta-box risk-${data.risk_level}">
          <div class="label">Risk Level</div>
          <div class="value">${data.risk_level}</div>
        </div>
        <div class="meta-box">
          <div class="label">Model Used</div>
          <div class="value" style="font-size:1rem;">${escapeHtml(data.model_used)}</div>
        </div>
      </div>

      <h4>Why this result?</h4>
      <ul class="reasons-list">${reasonsHtml}</ul>
    </div>
  `;
  container.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// ---------------------------------------------------------------------
// Tabs (used on the Admin panel: Predictions / Messages)
// ---------------------------------------------------------------------
function initTabs() {
  const tabButtons = document.querySelectorAll(".tab-btn");
  if (!tabButtons.length) return;

  tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(target).classList.add("active");
    });
  });
}

// ---------------------------------------------------------------------
// Contact form: simple client-side validation for instant feedback
// (server still validates again — never trust the client alone)
// ---------------------------------------------------------------------
function initContactValidation() {
  const form = document.getElementById("contactForm");
  if (!form) return;
  form.addEventListener("submit", (e) => {
    let valid = true;
    ["name", "email", "subject", "message"].forEach((field) => {
      const el = form.querySelector(`[name="${field}"]`);
      if (!el.value.trim()) {
        el.classList.add("invalid");
        valid = false;
      } else {
        el.classList.remove("invalid");
      }
    });
    if (!valid) e.preventDefault();
  });
}

// ---------------------------------------------------------------------
// Registration form: live password match / strength feedback
// ---------------------------------------------------------------------
function initRegisterValidation() {
  const form = document.getElementById("registerForm");
  if (!form) return;

  const pw = form.querySelector('[name="password"]');
  const confirm = form.querySelector('[name="confirm_password"]');
  const hint = document.getElementById("passwordMatchHint");

  function checkMatch() {
    if (!confirm.value) { hint.textContent = ""; return; }
    if (pw.value === confirm.value) {
      hint.textContent = "Passwords match ✓";
      hint.style.color = "var(--success)";
    } else {
      hint.textContent = "Passwords do not match";
      hint.style.color = "var(--danger)";
    }
  }
  if (pw && confirm && hint) {
    pw.addEventListener("input", checkMatch);
    confirm.addEventListener("input", checkMatch);
  }
}
