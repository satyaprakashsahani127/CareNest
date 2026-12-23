/**
 * Shared safe DOM helpers + Public & Parent Portal live API bindings.
 * Every string inserted from API responses is HTML-escaped via esc().
 */
function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtMoney(val) {
  const n = parseFloat(val);
  return Number.isFinite(n) ? `₹${n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : "₹0.00";
}

function tierLabel(tier) {
  if (tier === "tier_3") return "Tier 3 Gold Verified";
  if (tier === "tier_2") return "Tier 2 Background Cleared";
  if (tier === "tier_1") return "Tier 1 ID Verified";
  return "Pending Verification";
}

function statusBadgeClass(status) {
  const s = String(status || "").toLowerCase();
  if (["confirmed", "completed", "approved", "active", "published", "payout_deposited"].includes(s)) {
    return "bg-success-light text-success";
  }
  if (["pending", "reschedule_requested", "escrow_held", "held_pending_accept", "in_progress", "flagged"].includes(s)) {
    return "bg-warning-light text-dark";
  }
  if (["cancelled", "declined", "rejected", "suspended", "banned", "deleted"].includes(s)) {
    return "bg-danger-light text-danger";
  }
  return "bg-light text-dark border";
}

function notify(title, msg, type = "info") {
  if (typeof showToast === "function") showToast(title, msg, type);
}

function setNavbarUser() {
  const user = CareNestAPI.getUser();
  if (!user) return;
  document.querySelectorAll("header .dropdown button span.fw-semibold").forEach((el) => {
    el.textContent = user.full_name || `${user.first_name || ""} ${user.last_name || ""}`.trim() || user.email;
  });
}

function wireSignOutLinks() {
  document.querySelectorAll('a[href$="login.html"]').forEach((a) => {
    if (a.textContent.toLowerCase().includes("sign out")) {
      a.addEventListener("click", () => CareNestAPI.clearSession());
    }
  });
}

function ensureLoggedIn(expectedRoleHint) {
  if (!CareNestAPI.isLoggedIn()) {
    notify("Sign In Required", `Sign in (${expectedRoleHint}) to load live data.`, "info");
    return false;
  }
  return true;
}

/* ==================== PUBLIC HOME ==================== */
async function initPublicHome() {
  try {
    const res = await CareNestAPI.get("/caregivers/search/?sort=ai_best_match");
    const items = (res.data && res.data.results) || [];
    if (!items.length) return;
    // Update the featured caregivers cards grid (first row with 3 col-md-4 caregiver cards)
    const heading = Array.from(document.querySelectorAll("h2, h3")).find((h) =>
      h.textContent.includes("Featured Verified Caregivers")
    );
    const grid = heading ? heading.closest("section")?.querySelector(".row.g-4") : null;
    if (!grid) return;

    grid.innerHTML = items.slice(0, 3).map((cg) => `
      <div class="col-md-4">
        <div class="carenest-card p-4 h-100 bg-white d-flex flex-column justify-content-between">
          <div>
            <div class="d-flex justify-content-between align-items-start mb-2">
              <div class="d-flex gap-3 align-items-center">
                <img src="${esc(CareNestAPI.getAvatar(cg.full_name))}" alt="${esc(cg.full_name)}" class="rounded-circle border" width="56" height="56" style="object-fit:cover;">
                <div>
                  <h5 class="fw-bold mb-0">${esc(cg.full_name)}</h5>
                  <span class="badge-verified"><i class="bi bi-patch-check-fill"></i> ${esc(tierLabel(cg.verification_tier))}</span>
                </div>
              </div>
              <span class="fw-bold text-primary fs-5">${fmtMoney(cg.hourly_rate)}<small class="fs-7 text-muted">/hr</small></span>
            </div>
            <div class="small text-muted mb-2">
              <span class="star-rating"><i class="bi bi-star-fill"></i></span>
              <strong class="text-dark">${esc(cg.average_rating)}</strong> (${esc(cg.review_count)} reviews)
              <span class="ms-2">${esc(cg.city)}</span>
            </div>
            <p class="text-muted small mb-3">${esc(cg.headline || cg.bio)}</p>
            <div class="d-flex flex-wrap gap-1 mb-3">
              ${(cg.skills || []).slice(0, 3).map((s) => `<span class="badge-skill">${esc(s.name)}</span>`).join("")}
            </div>
          </div>
          <a href="../parent/caregiver_profile.html?id=${encodeURIComponent(cg.id)}" class="btn btn-outline-primary btn-sm w-100">View Profile</a>
        </div>
      </div>
    `).join("");
  } catch {
    // Keep static marketing cards visible if API is offline
  }
}

/* ==================== PARENT DASHBOARD ==================== */
async function initParentDashboard() {
  if (!ensureLoggedIn("parent@carenest.org")) return;
  try {
    const [meRes, bookRes, recRes] = await Promise.all([
      CareNestAPI.get("/accounts/me/"),
      CareNestAPI.get("/bookings/"),
      CareNestAPI.post("/recommendations/match/", { content_weight: 0.6, collaborative_weight: 0.4, top_k: 3 }).catch(() => null),
    ]);

    const user = meRes.data?.user;
    if (user) {
      CareNestAPI.saveSession(null, user);
      const greet = document.querySelector("main h3");
      if (greet && greet.textContent.includes("Welcome back")) {
        greet.textContent = `Welcome back, ${user.first_name}!`;
      }
    }

    const bookings = bookRes.data?.bookings || [];
    const upcoming = bookings.filter((b) => ["pending", "confirmed", "reschedule_requested", "in_progress"].includes(b.status));
    const completed = bookings.filter((b) => b.status === "completed");
    const completedHrs = completed.reduce((s, b) => s + (b.duration_hours || 0), 0);

    const statNums = document.querySelectorAll(".stat-card h3");
    if (statNums[0]) statNums[0].textContent = String(upcoming.length);
    if (statNums[1]) statNums[1].textContent = String(recRes?.data?.total ?? 0);
    if (statNums[2]) statNums[2].textContent = `${completedHrs} hrs`;

    // Update upcoming booking card if present
    const nextBooking = upcoming[0];
    const upCard = Array.from(document.querySelectorAll(".carenest-card")).find((c) => c.textContent.includes("Upcoming Care Session"));
    if (upCard && nextBooking) {
      const box = upCard.querySelector(".p-3.bg-light, .row");
      if (box) {
        box.innerHTML = `
          <div class="d-flex flex-column flex-sm-row justify-content-between align-items-sm-center gap-3 w-100">
            <div>
              <span class="badge ${statusBadgeClass(nextBooking.status)} mb-1">${esc(nextBooking.status.replace("_", " "))}</span>
              <h5 class="fw-bold mb-1">${esc(nextBooking.caregiver_name)}</h5>
              <div class="small text-muted">Ref: #${esc(nextBooking.booking_ref)} • ${esc(nextBooking.session_date)} • ${esc(nextBooking.start_time)} (${esc(nextBooking.duration_hours)} hrs)</div>
              <div class="small text-muted">Child: ${esc(nextBooking.child_name)} • ${esc(nextBooking.location)}</div>
            </div>
            <div class="text-sm-end">
              <div class="fw-bold text-primary fs-5 mb-2">${fmtMoney(nextBooking.pricing?.total)}</div>
              <a href="my_bookings.html" class="btn btn-outline-primary btn-sm">Manage Bookings</a>
            </div>
          </div>
        `;
      }
    }

    // Update Top AI Matches section if present
    const recs = recRes?.data?.recommendations || [];
    const recCard = Array.from(document.querySelectorAll(".carenest-card")).find((c) => c.textContent.includes("Top AI Matches"));
    if (recCard && recs.length) {
      const list = recCard.querySelector(".d-flex.flex-column.gap-3");
      if (list) {
        list.innerHTML = recs.slice(0, 2).map((r) => `
          <div class="p-3 bg-light rounded-3 d-flex justify-content-between align-items-center border">
            <div>
              <div class="fw-bold">${esc(r.full_name)} <span class="badge bg-success ms-1">${esc(r.match_percent)}% Match</span></div>
              <small class="text-muted">${esc((r.skills || []).slice(0, 2).join(" • "))} • ${fmtMoney(r.hourly_rate)}/hr</small>
            </div>
            <a href="booking.html?caregiver_id=${encodeURIComponent(r.caregiver_id)}" class="btn btn-primary btn-sm">Book</a>
          </div>
        `).join("");
      }
    }
  } catch (err) {
    notify("API Notice", err.message, "warning");
  }
}

/* ==================== PARENT PROFILE ==================== */
async function initParentProfile() {
  if (!ensureLoggedIn("parent@carenest.org")) return;
  const form = document.querySelector("main form");
  if (!form) return;

  try {
    const res = await CareNestAPI.get("/accounts/me/");
    const u = res.data?.user;
    if (u) {
      const h4 = document.querySelector("main h4");
      if (h4) h4.textContent = u.full_name;
      const inputs = form.querySelectorAll('input[type="text"], input[type="email"], input[type="tel"]');
      if (inputs[0]) inputs[0].value = u.first_name || "";
      if (inputs[1]) inputs[1].value = u.last_name || "";
      if (inputs[2]) inputs[2].value = u.email || "";
      if (inputs[3]) inputs[3].value = u.phone || "";
      if (inputs[4]) inputs[4].value = u.street_address || "";
      if (inputs[5]) inputs[5].value = u.apt_unit || "";
      if (inputs[6]) inputs[6].value = u.city || "";
      if (inputs[7]) inputs[7].value = u.state || "";
      if (inputs[8]) inputs[8].value = u.postal_code || "";
      if (inputs[9]) inputs[9].value = u.emergency_contact_name || "";
      if (inputs[10]) inputs[10].value = u.emergency_contact_phone || "";
      const rel = form.querySelector("select");
      if (rel && u.emergency_contact_relationship) rel.value = u.emergency_contact_relationship;
      const sms = document.getElementById("smsAlerts");
      const rec = document.getElementById("emailRecs");
      if (sms) sms.checked = Boolean(u.sms_alerts);
      if (rec) rec.checked = Boolean(u.email_recommendations);
    }
  } catch (err) {
    notify("API Notice", err.message, "warning");
  }

  form.removeAttribute("onsubmit");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const inputs = form.querySelectorAll('input[type="text"], input[type="email"], input[type="tel"]');
    const payload = {
      first_name: inputs[0]?.value.trim(),
      last_name: inputs[1]?.value.trim(),
      email: inputs[2]?.value.trim(),
      phone: inputs[3]?.value.trim(),
      street_address: inputs[4]?.value.trim(),
      apt_unit: inputs[5]?.value.trim(),
      city: inputs[6]?.value.trim(),
      state: inputs[7]?.value.trim(),
      postal_code: inputs[8]?.value.trim(),
      emergency_contact_name: inputs[9]?.value.trim(),
      emergency_contact_relationship: form.querySelector("select")?.value || "",
      emergency_contact_phone: inputs[10]?.value.trim(),
      sms_alerts: Boolean(document.getElementById("smsAlerts")?.checked),
      email_recommendations: Boolean(document.getElementById("emailRecs")?.checked),
    };
    try {
      const res = await CareNestAPI.patch("/accounts/me/", payload);
      CareNestAPI.saveSession(null, res.data.user);
      const h4 = document.querySelector("main h4");
      if (h4) h4.textContent = res.data.user.full_name;
      notify("Profile Saved", "Your profile changes are saved in SQLite!", "success");
    } catch (err) {
      notify("Save Failed", err.message, "danger");
    }
  });
}

/* ==================== CHILD REQUIREMENTS ==================== */
async function initChildRequirements() {
  if (!ensureLoggedIn("parent@carenest.org")) return;
  const form = document.querySelector("main form");
  if (!form) return;

  try {
    const res = await CareNestAPI.get("/bookings/child-requirements/");
    const child = (res.data?.children || [])[0];
    if (child) {
      const nameInput = form.querySelector('input[type="text"]');
      const selects = form.querySelectorAll("select");
      const notes = form.querySelector("textarea");
      const range = document.getElementById("budgetRange");
      const rangeVal = document.getElementById("budgetValue");
      if (nameInput) nameInput.value = child.child_name;
      if (selects[0]) selects[0].value = child.age_category;
      if (selects[1]) selects[1].value = child.language_preference;
      if (selects[2]) selects[2].value = child.typical_schedule;
      if (notes) notes.value = child.special_instructions || "";
      if (range && child.max_hourly_rate) {
        range.value = parseInt(child.max_hourly_rate, 10);
        if (rangeVal) rangeVal.textContent = `₹${range.value}/hr`;
      }
      // Show live tabs
      const tabBar = document.querySelector("main ul.nav-pills");
      if (tabBar) {
        tabBar.innerHTML = (res.data.children || []).map((c, i) => `
          <li class="nav-item">
            <span class="nav-link ${i === 0 ? "active" : "btn-light text-muted"} btn-sm fw-bold px-3">${esc(c.child_name)} (${esc(c.age_category)})</span>
          </li>
        `).join("");
      }
    }
  } catch (err) {
    notify("API Notice", err.message, "warning");
  }

  form.removeAttribute("onsubmit");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const nameInput = form.querySelector('input[type="text"]');
    const selects = form.querySelectorAll("select");
    const healthIds = ["peanutAllergy", "autismSupport", "asthmaCare", "speechTherapy"];
    const certIds = ["cprMandatory", "earlyEdu", "pottyTraining"];
    const getCheckedLabels = (ids) =>
      ids.filter((id) => document.getElementById(id)?.checked)
         .map((id) => form.querySelector(`label[for="${id}"]`)?.textContent.trim() || id);

    const payload = {
      child_name: nameInput?.value.trim() || "Child",
      age_category: selects[0]?.value,
      health_conditions: getCheckedLabels(healthIds),
      special_instructions: form.querySelector("textarea")?.value.trim() || "",
      required_certifications: getCheckedLabels(certIds),
      language_preference: selects[1]?.value || "English",
      creative_play: Boolean(document.getElementById("creativePlay")?.checked),
      typical_schedule: selects[2]?.value,
      max_hourly_rate: document.getElementById("budgetRange")?.value || 350,
    };
    try {
      await CareNestAPI.post("/bookings/child-requirements/", payload);
      notify("Saved", "Child requirements saved to SQLite! Opening AI matches...", "success");
      setTimeout(() => { window.location.href = "recommendations.html"; }, 900);
    } catch (err) {
      notify("Save Failed", err.message, "danger");
    }
  });
}

/* ==================== PARENT LISTING ==================== */
async function initParentListing() {
  const container = document.querySelector("main .d-flex.flex-column.gap-3, main .row.g-3");
  if (!container) return;
  try {
    const res = await CareNestAPI.get("/caregivers/search/?sort=ai_best_match");
    const items = res.data?.results || [];
    if (!items.length) return;
    container.innerHTML = items.map((cg) => `
      <div class="carenest-card p-4 bg-white shadow-sm w-100">
        <div class="row align-items-center g-3">
          <div class="col-md-auto text-center">
            <img src="${esc(CareNestAPI.getAvatar(cg.full_name))}" alt="${esc(cg.full_name)}" class="rounded-circle border" width="68" height="68" style="object-fit:cover;">
          </div>
          <div class="col-md">
            <div class="d-flex flex-wrap align-items-center gap-2 mb-1">
              <h5 class="fw-bold mb-0">${esc(cg.full_name)}</h5>
              <span class="badge-verified"><i class="bi bi-patch-check-fill"></i> ${esc(tierLabel(cg.verification_tier))}</span>
            </div>
            <p class="small text-muted mb-2">${esc(cg.headline || cg.bio)}</p>
            <div class="small text-muted mb-2">
              <i class="bi bi-star-fill text-warning"></i> <strong>${esc(cg.average_rating)}</strong> (${esc(cg.review_count)} reviews) • ${esc(cg.city)}, ${esc(cg.state)} • ${esc(cg.years_experience)}
            </div>
            <div class="d-flex flex-wrap gap-1">
              ${(cg.skills || []).map((s) => `<span class="badge-skill">${esc(s.name)}</span>`).join("")}
            </div>
          </div>
          <div class="col-md-auto text-md-end">
            <h4 class="fw-bold text-primary mb-2">${fmtMoney(cg.hourly_rate)}<small class="fs-7 text-muted">/hr</small></h4>
            <div class="d-flex flex-column gap-2">
              <a href="booking.html?caregiver_id=${encodeURIComponent(cg.id)}" class="btn btn-primary btn-sm fw-bold">Book Now</a>
              <a href="caregiver_profile.html?id=${encodeURIComponent(cg.id)}" class="btn btn-outline-primary btn-sm">View Profile</a>
            </div>
          </div>
        </div>
      </div>
    `).join("");
  } catch (err) {
    notify("API Notice", err.message, "warning");
  }
}

/* ==================== CAREGIVER PUBLIC PROFILE ==================== */
async function initCaregiverPublicProfile() {
  const params = new URLSearchParams(window.location.search);
  let cgId = params.get("id");
  try {
    if (!cgId) {
      const list = await CareNestAPI.get("/caregivers/search/");
      cgId = list.data?.results?.[0]?.id;
    }
    if (!cgId) return;
    const res = await CareNestAPI.get(`/caregivers/${encodeURIComponent(cgId)}/`);
    const cg = res.data?.profile;
    if (!cg) return;

    const main = document.querySelector("main .container-fluid, main");
    const nameEl = main.querySelector("h2, h3");
    if (nameEl) nameEl.textContent = cg.full_name;
    document.querySelectorAll('a[href^="booking.html"]').forEach((a) => {
      a.href = `booking.html?caregiver_id=${encodeURIComponent(cg.id)}&caregiver=${encodeURIComponent(cg.full_name)}&rate=${encodeURIComponent(cg.hourly_rate)}`;
    });

    // Inject a clean live details banner at the top of main
    const existing = document.getElementById("liveCgBanner");
    if (existing) existing.remove();
    const banner = document.createElement("div");
    banner.id = "liveCgBanner";
    banner.className = "carenest-card p-4 mb-4 bg-white border-start border-success border-4";
    banner.innerHTML = `
      <div class="d-flex flex-column flex-md-row justify-content-between gap-3">
        <div>
          <span class="badge-verified mb-1"><i class="bi bi-patch-check-fill"></i> ${esc(tierLabel(cg.verification_tier))}</span>
          <h4 class="fw-bold mb-1">${esc(cg.full_name)}</h4>
          <p class="small text-muted mb-2">${esc(cg.headline || "")}</p>
          <p class="small mb-2">${esc(cg.bio || "")}</p>
          <div class="small text-muted mb-2">
            <i class="bi bi-star-fill text-warning"></i> <strong>${esc(cg.average_rating)}</strong> (${esc(cg.review_count)} genuine reviews) • ${esc(cg.city)}, ${esc(cg.state)} • Travel radius: ${esc(cg.travel_radius_miles)} mi
          </div>
          <div class="d-flex flex-wrap gap-1 mb-2">
            ${(cg.skills || []).map((s) => `<span class="badge-skill">${esc(s.name)}</span>`).join("")}
          </div>
          <div class="small text-muted"><strong>Languages:</strong> ${(cg.languages || []).map((l) => `${esc(l.language)} (${esc(l.proficiency)})`).join(", ") || "—"}</div>
        </div>
        <div class="text-md-end text-nowrap">
          <div class="text-muted small">Live Hourly Rate</div>
          <h3 class="fw-bold text-primary mb-2">${fmtMoney(cg.hourly_rate)}/hr</h3>
          <a href="booking.html?caregiver_id=${encodeURIComponent(cg.id)}" class="btn btn-primary fw-bold">Book ${esc(cg.full_name.split(" ")[0])}</a>
        </div>
      </div>
      ${(cg.reviews || []).length ? `<hr><h6 class="fw-bold mb-2">Verified Reviews (SQLite)</h6>` + cg.reviews.map((r) => `
        <div class="p-2 bg-light rounded border small mb-2">
          <strong>${esc(r.author_name)}</strong> • <i class="bi bi-star-fill text-warning"></i> ${esc(r.rating)} — <em>${esc(r.headline)}</em>
          <div class="text-muted">${esc(r.comment)}</div>
          ${r.caregiver_reply ? `<div class="mt-1 text-primary"><strong>Reply:</strong> ${esc(r.caregiver_reply)}</div>` : ""}
        </div>`).join("") : ""}
    `;
    const firstChild = document.querySelector("main .container-fluid > *, main > *");
    if (firstChild) firstChild.parentNode.insertBefore(banner, firstChild);
  } catch (err) {
    notify("API Notice", err.message, "warning");
  }
}

/* ==================== PARENT BOOKING CHECKOUT ==================== */
async function initParentBooking() {
  const params = new URLSearchParams(window.location.search);
  let cgId = params.get("caregiver_id");
  let cgRate = params.get("rate") || "250.00";
  let cgName = params.get("caregiver") || "Neha Verma";

  try {
    if (!cgId) {
      const res = await CareNestAPI.get("/caregivers/search/");
      const first = res.data?.results?.[0];
      if (first) {
        cgId = String(first.id);
        cgRate = first.hourly_rate;
        cgName = first.full_name;
      }
    } else {
      const res = await CareNestAPI.get(`/caregivers/${encodeURIComponent(cgId)}/`);
      if (res.data?.profile) {
        cgRate = res.data.profile.hourly_rate;
        cgName = res.data.profile.full_name;
      }
    }
  } catch { /* fallback to query params */ }

  const nameEl = document.getElementById("caregiverName");
  if (nameEl) nameEl.textContent = cgName;
  const rateHeading = document.querySelector("main h3.text-primary");
  if (rateHeading) rateHeading.innerHTML = `${fmtMoney(cgRate)}<small class="fs-6 text-muted">/hr</small>`;

  async function refreshQuote(hours) {
    try {
      const q = await CareNestAPI.post("/bookings/quote/", { hourly_rate: cgRate, duration_hours: Number(hours) });
      const d = q.data;
      if (document.getElementById("summaryHours")) document.getElementById("summaryHours").textContent = `${d.duration_hours} Hours`;
      if (document.getElementById("calcHours")) document.getElementById("calcHours").textContent = String(d.duration_hours);
      if (document.getElementById("calcSubtotal")) document.getElementById("calcSubtotal").textContent = fmtMoney(d.subtotal);
      if (document.getElementById("calcTotal")) document.getElementById("calcTotal").textContent = fmtMoney(d.total);
    } catch { /* ignore */ }
  }

  const durSel = document.getElementById("bookingDuration");
  if (durSel) {
    durSel.addEventListener("change", () => refreshQuote(durSel.value));
    refreshQuote(durSel.value);
  }

  const form = document.getElementById("bookingForm");
  if (form) {
    form.removeAttribute("onsubmit");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!ensureLoggedIn("parent@carenest.org")) return;
      const dateInput = form.querySelector('input[type="date"]');
      const startSel = form.querySelectorAll("select")[1];
      const locInput = form.querySelector('input[type="text"]');
      const notes = form.querySelector("textarea");
      const phoneInput = form.querySelector('input[type="tel"]');
      const childText = document.getElementById("childSelect")?.value || "Aarav";
      const childName = childText.split("(")[0].trim();

      try {
        const res = await CareNestAPI.post("/bookings/", {
          caregiver_id: Number(cgId),
          child_name: childName,
          session_date: dateInput?.value,
          start_time: startSel?.value || "9:00 AM",
          duration_hours: Number(durSel?.value || 4),
          location: locInput?.value.trim(),
          instructions: notes?.value.trim() || "",
          emergency_phone: phoneInput?.value.trim(),
          policy_accepted: Boolean(document.getElementById("bookingAgree")?.checked),
        });
        const ref = res.data?.booking?.booking_ref;
        notify("Booking Created", `Saved in SQLite! Ref #${ref}`, "success");
        setTimeout(() => { window.location.href = "my_bookings.html"; }, 1000);
      } catch (err) {
        notify("Booking Failed", err.message, "danger");
      }
    });
  }
}

/* ==================== PARENT MY BOOKINGS ==================== */
async function initParentMyBookings() {
  if (!ensureLoggedIn("parent@carenest.org")) return;
  const list = document.querySelector("main .d-flex.flex-column.gap-3");
  if (!list) return;

  async function render() {
    try {
      const res = await CareNestAPI.get("/bookings/");
      const items = res.data?.bookings || [];
      if (!items.length) {
        list.innerHTML = '<div class="carenest-card p-4 bg-white text-center text-muted">No bookings found yet.</div>';
        return;
      }
      list.innerHTML = items.map((b) => `
        <div class="carenest-card p-4 bg-white shadow-sm">
          <div class="row align-items-center g-3">
            <div class="col-md">
              <div class="d-flex flex-wrap align-items-center gap-2 mb-1">
                <h5 class="fw-bold mb-0">${esc(b.caregiver_name)}</h5>
                <span class="badge ${statusBadgeClass(b.status)} px-3 py-1 rounded-pill">${esc(b.status.replace(/_/g, " "))}</span>
                <span class="badge bg-light text-dark border small">Escrow: ${esc(b.escrow_status.replace(/_/g, " "))}</span>
                <span class="text-muted small">Ref: #${esc(b.booking_ref)}</span>
              </div>
              <div class="small text-muted mb-1">
                <i class="bi bi-calendar-event text-primary me-1"></i>${esc(b.session_date)} • ${esc(b.start_time)} (${esc(b.duration_hours)} hrs) • Child: <strong>${esc(b.child_name)}</strong>
              </div>
              <div class="small text-muted"><i class="bi bi-geo-alt text-danger me-1"></i>${esc(b.location)}</div>
            </div>
            <div class="col-md-auto text-md-end">
              <h4 class="fw-bold text-primary mb-2">${fmtMoney(b.pricing?.total)}</h4>
              <div class="d-flex flex-wrap gap-2 justify-content-md-end">
                ${["pending", "confirmed", "reschedule_requested"].includes(b.status) ? `
                  <button class="btn btn-outline-danger btn-sm" data-cancel-ref="${esc(b.booking_ref)}">Cancel</button>
                ` : ""}
                ${b.status === "completed" ? `
                  <a href="reviews.html?booking_ref=${encodeURIComponent(b.booking_ref)}&caregiver_id=${encodeURIComponent(b.caregiver_id)}" class="btn btn-primary btn-sm">Write Review</a>
                ` : ""}
              </div>
            </div>
          </div>
        </div>
      `).join("");

      list.querySelectorAll("[data-cancel-ref]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CareNestAPI.post(`/bookings/${encodeURIComponent(btn.dataset.cancelRef)}/cancel/`, { note: "Cancelled by parent" });
            notify("Booking Cancelled", `Ref #${btn.dataset.cancelRef} cancelled & refunded.`, "warning");
            render();
          } catch (err) {
            notify("Cancel Failed", err.message, "danger");
          }
        });
      });
    } catch (err) {
      notify("API Notice", err.message, "warning");
    }
  }
  render();
}

/* ==================== PARENT REVIEWS (Submit + Live List) ==================== */
async function initParentReviews() {
  const params = new URLSearchParams(window.location.search);
  const bookingRef = params.get("booking_ref") || `CN-WEB-${Date.now().toString().slice(-5)}`;
  let caregiverId = params.get("caregiver_id");

  try {
    if (!caregiverId) {
      const s = await CareNestAPI.get("/caregivers/search/");
      caregiverId = s.data?.results?.[0]?.id || 1;
    }
    const rRes = await CareNestAPI.get("/reviews/");
    const pastCol = document.querySelector("main .col-lg-5 .carenest-card");
    const items = rRes.data?.reviews || [];
    if (pastCol && items.length) {
      const heading = pastCol.querySelector("h5")?.outerHTML || '<h5 class="fw-bold mb-3">Published Reviews</h5>';
      pastCol.innerHTML = heading + items.map((r) => `
        <div class="p-3 bg-light rounded-3 mb-3 border">
          <div class="d-flex justify-content-between align-items-start mb-1">
            <div>
              <h6 class="fw-bold mb-0">${esc(r.caregiver_name)}</h6>
              <small class="text-muted">By ${esc(r.author_name)} • ${esc(r.created_at.slice(0, 10))}</small>
            </div>
            <span class="badge-verified"><i class="bi bi-check2-circle"></i> Verified Genuine</span>
          </div>
          <div class="small fw-semibold text-warning mb-1">${"★".repeat(r.rating)}${"☆".repeat(5 - r.rating)}</div>
          <p class="small text-muted mb-0">"${esc(r.comment)}"</p>
        </div>
      `).join("");
    }
  } catch { /* ignore */ }

  const form = document.querySelector("main form");
  if (form) {
    form.removeAttribute("onsubmit");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!ensureLoggedIn("parent@carenest.org")) return;
      const rating = Number(document.getElementById("ratingValue")?.value || 5);
      const selects = form.querySelectorAll("select");
      const headline = form.querySelector('input[type="text"]')?.value.trim();
      const comment = document.getElementById("reviewText")?.value.trim();
      try {
        const res = await CareNestAPI.post("/reviews/", {
          booking_ref: bookingRef,
          caregiver_id: Number(caregiverId),
          rating,
          punctuality_rating: parseInt(selects[0]?.value || "5", 10) || 5,
          safety_rating: parseInt(selects[1]?.value || "5", 10) || 5,
          headline,
          comment,
        });
        const flagged = res.data?.review?.is_suspicious;
        notify(
          flagged ? "Flagged for Moderation" : "Review Published",
          res.message,
          flagged ? "warning" : "success"
        );
        setTimeout(() => window.location.reload(), 1000);
      } catch (err) {
        notify("Submit Failed", err.message, "danger");
      }
    });
  }
}

window.addEventListener("DOMContentLoaded", () => {
  setNavbarUser();
  wireSignOutLinks();
  const path = window.location.pathname.toLowerCase();
  if (path.endsWith("/public/index.html")) initPublicHome();
  else if (path.endsWith("/parent/dashboard.html")) initParentDashboard();
  else if (path.endsWith("/parent/profile.html")) initParentProfile();
  else if (path.endsWith("/parent/child_requirements.html")) initChildRequirements();
  else if (path.endsWith("/parent/listing.html")) initParentListing();
  else if (path.endsWith("/parent/caregiver_profile.html")) initCaregiverPublicProfile();
  else if (path.endsWith("/parent/booking.html")) initParentBooking();
  else if (path.endsWith("/parent/my_bookings.html")) initParentMyBookings();
  else if (path.endsWith("/parent/reviews.html")) initParentReviews();
});
