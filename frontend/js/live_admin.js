/**
 * Admin Portal live API bindings (Pages 31-40).
 * Every API field inserted into HTML is escaped via admEsc().
 */
function admEsc(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function admToast(t, m, type = "info") {
  if (typeof showToast === "function") showToast(t, m, type);
}

function admGuard() {
  if (!CareNestAPI.isLoggedIn()) {
    admToast("Admin Sign-In Required", "Sign in as admin@carenest.org to access live admin controls.", "info");
    return false;
  }
  return true;
}

function admSetupHeader() {
  const u = CareNestAPI.getUser();
  if (u) {
    document.querySelectorAll("header .dropdown button span.fw-semibold").forEach((el) => {
      el.textContent = `${u.full_name || u.email}`;
    });
  }
  document.querySelectorAll('a[href$="login.html"]').forEach((a) => {
    if (a.textContent.toLowerCase().includes("sign out")) {
      a.addEventListener("click", () => CareNestAPI.clearSession());
    }
  });
}

async function admDashboardQueues() {
  if (!admGuard()) return;
  try {
    const [verRes, flagRes] = await Promise.all([
      CareNestAPI.get("/admin-panel/verifications/"),
      CareNestAPI.get("/reviews/suspicious/"),
    ]);

    const verItems = verRes.data?.queue || [];
    const flagItems = flagRes.data?.flagged_reviews || [];

    const verPanel = Array.from(document.querySelectorAll(".carenest-card")).find((c) =>
      c.textContent.includes("Caregiver Verification Queue")
    );
    const verList = verPanel?.querySelector(".d-flex.flex-column.gap-3");
    if (verList) {
      verList.innerHTML = verItems.length ? verItems.map((cp) => `
        <div class="p-3 bg-light rounded-3 d-flex justify-content-between align-items-center border">
          <div>
            <h6 class="fw-bold mb-0">${admEsc(cp.caregiver_name)}</h6>
            <small class="text-muted">${admEsc(cp.email)} • ${admEsc(cp.city)}</small>
          </div>
          <div class="d-flex gap-2">
            <button class="btn btn-success btn-sm fw-bold" data-approve-id="${admEsc(cp.id)}">Approve</button>
            <a href="verifications.html" class="btn btn-outline-secondary btn-sm">Inspect</a>
          </div>
        </div>`).join("") : '<div class="p-3 bg-light rounded border small text-muted">No pending verifications!</div>';

      verList.querySelectorAll("[data-approve-id]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CareNestAPI.post(`/admin-panel/verifications/${encodeURIComponent(btn.dataset.approveId)}/decision/`, {
              decision: "approve_tier_3",
              remarks: "Approved from Admin Dashboard.",
            });
            admToast("Approved", "Caregiver approved as Tier 3 Gold & visible in search!", "success");
            admDashboardQueues();
          } catch (err) {
            admToast("Failed", err.message, "danger");
          }
        });
      });
    }

    const flagPanel = Array.from(document.querySelectorAll(".carenest-card")).find((c) =>
      c.textContent.includes("AI Fake Review Anomaly Alerts")
    );
    const flagList = flagPanel?.querySelector(".d-flex.flex-column.gap-3");
    if (flagList) {
      flagList.innerHTML = flagItems.length ? flagItems.map((r) => `
        <div class="p-3 bg-danger-light rounded-3 border border-danger border-opacity-25">
          <div class="d-flex justify-content-between small mb-1">
            <span class="badge bg-danger text-white">Flagged Review</span>
            <span class="text-muted">Target: ${admEsc(r.caregiver_name)}</span>
          </div>
          <p class="small text-dark fw-semibold mb-2">"${admEsc(r.comment)}"</p>
          <div class="d-flex gap-2 justify-content-end">
            <button class="btn btn-sm btn-danger" data-mod="delete" data-rid="${admEsc(r.id)}">Delete</button>
            <button class="btn btn-sm btn-outline-secondary" data-mod="dismiss_flag" data-rid="${admEsc(r.id)}">Dismiss</button>
          </div>
        </div>`).join("") : '<div class="p-3 bg-light rounded border small text-muted">No flagged reviews!</div>';

      flagList.querySelectorAll("[data-mod]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CareNestAPI.post(`/reviews/${encodeURIComponent(btn.dataset.rid)}/moderate/`, { action: btn.dataset.mod });
            admToast("Moderated", `Review #${btn.dataset.rid} updated (${btn.dataset.mod}).`, "success");
            admDashboardQueues();
          } catch (err) {
            admToast("Failed", err.message, "danger");
          }
        });
      });
    }
  } catch (err) {
    admToast("API Notice", err.message, "warning");
  }
}

async function admUsers() {
  if (!admGuard()) return;
  const tbody = document.querySelector("main table tbody");
  if (!tbody) return;
  async function load() {
    try {
      const res = await CareNestAPI.get("/admin-panel/users/");
      const users = res.data?.users || [];
      tbody.innerHTML = users.map((u) => `
        <tr>
          <td><div class="fw-bold">${admEsc(u.full_name)}</div><span class="text-muted">${admEsc(u.email)}</span></td>
          <td><span class="badge bg-light text-dark border text-capitalize">${admEsc(u.role)}</span></td>
          <td>${admEsc(u.is_active ? "Active" : "Inactive")}</td>
          <td class="text-muted">${admEsc(u.date_joined.slice(0, 10))}</td>
          <td><span class="badge ${u.account_status === "active" ? "bg-success-light text-success" : "bg-danger-light text-danger"}">${admEsc(u.account_status)}</span></td>
          <td class="text-end">
            ${u.role !== "admin" ? `
              <button class="btn btn-sm ${u.account_status === "active" ? "btn-outline-warning" : "btn-outline-success"}"
                data-uid="${admEsc(u.id)}" data-next="${u.account_status === "active" ? "suspended" : "active"}">
                ${u.account_status === "active" ? "Suspend" : "Activate"}
              </button>` : '<span class="badge bg-light text-muted border">Protected</span>'}
          </td>
        </tr>`).join("");

      tbody.querySelectorAll("[data-uid]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CareNestAPI.post(`/admin-panel/users/${encodeURIComponent(btn.dataset.uid)}/status/`, { status: btn.dataset.next });
            admToast("Updated", `User status set to ${btn.dataset.next}.`, "success");
            load();
          } catch (err) {
            admToast("Failed", err.message, "danger");
          }
        });
      });
    } catch (err) {
      admToast("API Notice", err.message, "warning");
    }
  }
  load();
}

async function admCaregivers() {
  if (!admGuard()) return;
  const tbody = document.querySelector("main table tbody");
  if (!tbody) return;
  try {
    const res = await CareNestAPI.get("/admin-panel/caregivers/");
    const items = res.data?.caregivers || [];
    tbody.innerHTML = items.map((c) => `
      <tr>
        <td><div class="fw-bold">${admEsc(c.full_name)}</div><span class="text-muted">${admEsc(c.email)}</span></td>
        <td>${(c.skills || []).map((s) => `<span class="badge-skill me-1">${admEsc(s)}</span>`).join("")}</td>
        <td><span class="badge bg-light text-dark border">${admEsc(c.verification_tier)} (${admEsc(c.verification_status)})</span></td>
        <td><strong>₹${admEsc(c.hourly_rate)}/hr</strong></td>
        <td><i class="bi bi-star-fill text-warning"></i> <strong>${admEsc(c.average_rating)}</strong> (${admEsc(c.review_count)})</td>
        <td>
          <div class="form-check form-switch">
            <input class="form-check-input" type="checkbox" ${c.is_visible_in_search ? "checked" : ""} data-cid="${admEsc(c.id)}">
          </div>
        </td>
        <td class="text-end"><a href="../parent/caregiver_profile.html?id=${encodeURIComponent(c.id)}" class="btn btn-sm btn-outline-primary" target="_blank">Profile</a></td>
      </tr>`).join("");

    tbody.querySelectorAll("[data-cid]").forEach((cb) => {
      cb.addEventListener("change", async () => {
        try {
          await CareNestAPI.post(`/admin-panel/caregivers/${encodeURIComponent(cb.dataset.cid)}/visibility/`, { is_visible: cb.checked });
          admToast("Visibility Updated", `Caregiver search visibility set to ${cb.checked ? "Active" : "Hidden"}.`, "success");
        } catch (err) {
          admToast("Failed", err.message, "danger");
        }
      });
    });
  } catch (err) {
    admToast("API Notice", err.message, "warning");
  }
}

async function admVerifications() {
  if (!admGuard()) return;
  const feed = document.querySelector("main .d-flex.flex-column.gap-3");
  if (!feed) return;
  async function load() {
    try {
      const res = await CareNestAPI.get("/admin-panel/verifications/");
      const queue = res.data?.queue || [];
      feed.innerHTML = queue.length ? queue.map((cp) => `
        <div class="carenest-card p-4 bg-white shadow-sm border-start border-warning border-5">
          <div class="d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-3">
            <div>
              <h5 class="fw-bold mb-1">${admEsc(cp.caregiver_name)}</h5>
              <div class="small text-muted">${admEsc(cp.email)} • ${admEsc(cp.city)} • ${admEsc(cp.headline)}</div>
              <div class="small text-muted mt-1">Documents submitted: ${admEsc((cp.documents || []).length)}</div>
            </div>
            <div class="d-flex flex-wrap gap-2">
              <button class="btn btn-success btn-sm fw-bold" data-vid="${admEsc(cp.id)}" data-dec="approve_tier_3">Approve Tier 3</button>
              <button class="btn btn-outline-warning btn-sm" data-vid="${admEsc(cp.id)}" data-dec="request_resubmission">Resubmit</button>
              <button class="btn btn-outline-danger btn-sm" data-vid="${admEsc(cp.id)}" data-dec="reject">Reject</button>
            </div>
          </div>
        </div>`).join("") : '<div class="carenest-card p-4 bg-white text-center text-muted">Verification queue is clear!</div>';

      feed.querySelectorAll("[data-vid]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CareNestAPI.post(`/admin-panel/verifications/${encodeURIComponent(btn.dataset.vid)}/decision/`, {
              decision: btn.dataset.dec,
              remarks: `Decision '${btn.dataset.dec}' recorded via Admin Queue.`,
            });
            admToast("Decision Saved", `Recorded '${btn.dataset.dec}' + audit log!`, "success");
            load();
          } catch (err) {
            admToast("Failed", err.message, "danger");
          }
        });
      });
    } catch (err) {
      admToast("API Notice", err.message, "warning");
    }
  }
  load();
}

async function admBookings() {
  if (!admGuard()) return;
  const tbody = document.querySelector("main table tbody");
  if (!tbody) return;
  try {
    const res = await CareNestAPI.get("/admin-panel/bookings/");
    const items = res.data?.bookings || [];
    const h4s = document.querySelectorAll("main h4");
    if (h4s[1]) h4s[1].textContent = `₹${res.data?.escrow_held || "0.00"}`;
    tbody.innerHTML = items.map((b) => `
      <tr>
        <td><span class="fw-bold font-monospace text-primary">#${admEsc(b.booking_ref)}</span></td>
        <td><div>${admEsc(b.parent)}</div><small class="text-muted">→ ${admEsc(b.caregiver)}</small></td>
        <td>${admEsc(b.session_date)}</td>
        <td><strong>₹${admEsc(b.total_amount)}</strong></td>
        <td><span class="badge bg-light text-dark border">${admEsc(b.escrow_status)}</span></td>
        <td><span class="badge bg-primary-light text-primary">${admEsc(b.status)}</span></td>
        <td class="text-end"><span class="small text-muted">Tracked</span></td>
      </tr>`).join("");
  } catch (err) {
    admToast("API Notice", err.message, "warning");
  }
}

async function admReviews() {
  if (!admGuard()) return;
  const tbody = document.querySelector("main table tbody");
  if (!tbody) return;
  async function load() {
    try {
      const res = await CareNestAPI.get("/reviews/?include_all=1");
      const items = res.data?.reviews || [];
      tbody.innerHTML = items.map((r) => `
        <tr>
          <td><div class="fw-bold">${admEsc(r.author_name)}</div></td>
          <td>${admEsc(r.caregiver_name)}</td>
          <td><strong class="text-warning">${"★".repeat(r.rating)}</strong> <span class="text-muted">${admEsc(r.comment)}</span></td>
          <td>${r.authenticity_score != null ? `${(r.authenticity_score * 100).toFixed(1)}%` : "—"} ${r.is_suspicious ? '<span class="badge bg-danger ms-1">Flagged</span>' : ""}</td>
          <td><span class="badge bg-light text-dark border">${admEsc(r.moderation_status)}</span></td>
          <td class="text-end">
            <button class="btn btn-sm btn-outline-success" data-act="publish" data-id="${admEsc(r.id)}">Publish</button>
            <button class="btn btn-sm btn-outline-danger" data-act="hide" data-id="${admEsc(r.id)}">Hide</button>
          </td>
        </tr>`).join("");

      tbody.querySelectorAll("[data-act]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CareNestAPI.post(`/reviews/${encodeURIComponent(btn.dataset.id)}/moderate/`, { action: btn.dataset.act });
            admToast("Updated", `Review #${btn.dataset.id} set to ${btn.dataset.act}.`, "success");
            load();
          } catch (err) {
            admToast("Failed", err.message, "danger");
          }
        });
      });
    } catch (err) {
      admToast("API Notice", err.message, "warning");
    }
  }
  load();
}

async function admSuspiciousReviews() {
  if (!admGuard()) return;
  const feed = document.querySelector("main .d-flex.flex-column.gap-3");
  if (!feed) return;
  async function load() {
    try {
      const res = await CareNestAPI.get("/reviews/suspicious/");
      const items = res.data?.flagged_reviews || [];
      feed.innerHTML = items.length ? items.map((r) => `
        <div class="carenest-card p-4 bg-white shadow-sm border-start border-danger border-4">
          <div class="d-flex justify-content-between align-items-start gap-3">
            <div>
              <span class="badge bg-danger text-white mb-2">Suspicious Review #${admEsc(r.id)}</span>
              <span class="small text-muted ms-2">Target: <strong>${admEsc(r.caregiver_name)}</strong></span>
              <div class="p-3 bg-light rounded border my-2 fw-semibold">"${admEsc(r.comment)}"</div>
              <div class="d-flex flex-wrap gap-1">${(r.nlp_flags || []).map((f) => `<span class="badge bg-danger-light text-danger border">${admEsc(f)}</span>`).join("")}</div>
            </div>
            <div class="d-flex flex-column gap-2 text-nowrap">
              <button class="btn btn-danger btn-sm fw-bold" data-act="delete" data-id="${admEsc(r.id)}">Delete Review</button>
              <button class="btn btn-outline-secondary btn-sm" data-act="dismiss_flag" data-id="${admEsc(r.id)}">Dismiss Flag</button>
            </div>
          </div>
        </div>`).join("") : '<div class="carenest-card p-4 bg-white text-center text-muted">No suspicious reviews in the queue!</div>';

      feed.querySelectorAll("[data-act]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CareNestAPI.post(`/reviews/${encodeURIComponent(btn.dataset.id)}/moderate/`, { action: btn.dataset.act });
            admToast("Moderated", `Action '${btn.dataset.act}' applied to review #${btn.dataset.id}.`, "success");
            load();
          } catch (err) {
            admToast("Failed", err.message, "danger");
          }
        });
      });
    } catch (err) {
      admToast("API Notice", err.message, "warning");
    }
  }
  load();
}

async function admChatbotKB() {
  const tbody = document.querySelector("main table tbody");
  async function load() {
    if (!tbody) return;
    try {
      const res = await CareNestAPI.get("/chatbot/knowledge-base/");
      const intents = res.data?.intents || [];
      tbody.innerHTML = intents.map((i) => `
        <tr>
          <td><div class="fw-bold font-monospace">${admEsc(i.intent_code)}</div><small class="text-muted">${admEsc(i.response_text.slice(0, 70))}...</small></td>
          <td><span class="badge bg-primary-light text-primary">${admEsc(i.category)}</span></td>
          <td><span class="badge bg-light text-dark border">${(i.training_phrases || []).length} phrases</span></td>
          <td class="text-end"><span class="badge bg-success-light text-success">Active</span></td>
        </tr>`).join("");
    } catch (err) {
      admToast("API Notice", err.message, "warning");
    }
  }
  load();

  const simForm = document.querySelector("main .col-lg-4 form");
  if (simForm) {
    simForm.removeAttribute("onsubmit");
    simForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!admGuard()) return;
      const q = document.getElementById("testQueryInput")?.value.trim();
      try {
        const res = await CareNestAPI.post("/chatbot/simulate/", { message: q });
        const d = res.data || {};
        const box = document.getElementById("simResult");
        if (box) {
          box.innerHTML = `
            <div class="d-flex justify-content-between mb-1"><span class="text-muted">Predicted Intent:</span>
              <span class="badge ${d.predicted_intent ? "bg-success-light text-success" : "bg-warning-light text-dark"} font-monospace">${admEsc(d.predicted_intent || "fallback")}</span></div>
            <div class="d-flex justify-content-between mb-2"><span class="text-muted">Confidence:</span><strong>${Math.round((d.confidence || 0) * 100)}%</strong></div>
            <hr class="my-2"><p class="mb-0">${admEsc(d.resolved_answer || "")}</p>`;
        }
      } catch (err) {
        admToast("Simulate Failed", err.message, "danger");
      }
    });
  }

  const addForm = document.querySelector("#addIntentModal form");
  if (addForm) {
    addForm.removeAttribute("onsubmit");
    addForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!admGuard()) return;
      const code = addForm.querySelector('input[type="text"]')?.value.trim();
      const cat = addForm.querySelector("select")?.value;
      const areas = addForm.querySelectorAll("textarea");
      const phrases = (areas[0]?.value || "").split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
      const reply = areas[1]?.value.trim();
      try {
        await CareNestAPI.post("/chatbot/knowledge-base/", {
          intent_code: code,
          category: cat,
          training_phrases: phrases,
          response_text: reply,
        });
        admToast("Intent Saved", `"${code}" saved live to SQLite!`, "success");
        bootstrap.Modal.getInstance(document.getElementById("addIntentModal"))?.hide();
        load();
      } catch (err) {
        admToast("Save Failed", err.message, "danger");
      }
    });
  }
}

async function admReports() {
  if (!admGuard()) return;
  try {
    const res = await CareNestAPI.get("/admin-panel/reports/");
    const m = res.data?.metrics || {};
    const statNums = document.querySelectorAll(".stat-card h3");
    if (statNums[0]) statNums[0].textContent = String(m.users_total ?? 0);
    if (statNums[1]) statNums[1].textContent = String(m.caregivers_approved ?? 0);
    if (statNums[2]) statNums[2].textContent = String(m.reviews_total ?? 0);
    if (statNums[3]) statNums[3].textContent = String(m.reviews_flagged ?? 0);
  } catch (err) {
    admToast("API Notice", err.message, "warning");
  }
}

async function admMonitoring() {
  if (!admGuard()) return;
  try {
    const res = await CareNestAPI.get("/admin-panel/monitoring/");
    const d = res.data || {};
    const c = d.components || {};
    const counts = d.counts || {};
    const tbody = document.querySelector("main table tbody");
    if (tbody) {
      const rows = [
        ["REST Backend API", `Django ${d.runtime?.django_version || ""}`, c.rest_api],
        ["SQLite Database Engine", `${counts.users ?? 0} users • ${counts.bookings ?? 0} bookings • ${counts.reviews ?? 0} reviews`, c.database],
        ["AI Hybrid Recommender", "hybrid-tfidf-v1.0 (scikit-learn)", c.ai_recommendations],
        ["AI Fake Review NLP", "nlp-spam-tfidf-v1.0 (TF-IDF + LogReg)", c.ai_fake_review_nlp],
        ["NLP Childcare Chatbot", `chatbot-tfidf-v1.1 (${counts.chatbot_intents ?? 0} KB intents)`, c.ai_chatbot_nlp],
      ];
      tbody.innerHTML = rows.map(([name, info, st]) => `
        <tr>
          <td><strong>${admEsc(name)}</strong></td>
          <td>Live Service</td>
          <td>${admEsc(info)}</td>
          <td>Python ${admEsc(d.runtime?.python_version || "")}</td>
          <td class="text-end"><span class="badge bg-success-light text-success fw-bold text-uppercase">${admEsc(st)}</span></td>
        </tr>`).join("");
    }
  } catch (err) {
    admToast("API Notice", err.message, "warning");
  }
}

window.addEventListener("DOMContentLoaded", () => {
  admSetupHeader();
  const path = window.location.pathname.toLowerCase();
  if (path.endsWith("/admin/dashboard.html")) admDashboardQueues();
  else if (path.endsWith("/admin/users.html")) admUsers();
  else if (path.endsWith("/admin/caregivers.html")) admCaregivers();
  else if (path.endsWith("/admin/verifications.html")) admVerifications();
  else if (path.endsWith("/admin/bookings.html")) admBookings();
  else if (path.endsWith("/admin/reviews.html")) admReviews();
  else if (path.endsWith("/admin/suspicious_reviews.html")) admSuspiciousReviews();
  else if (path.endsWith("/admin/chatbot_kb.html")) admChatbotKB();
  else if (path.endsWith("/admin/reports.html")) admReports();
  else if (path.endsWith("/admin/monitoring.html")) admMonitoring();
});
