/**
 * Caregiver Portal live API bindings (Pages 19-30).
 * Uses CareNestAPI + safe HTML escaping helper esc().
 */
function cgEsc(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function cgMoney(v) {
  const n = parseFloat(v);
  return Number.isFinite(n) ? `₹${n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : "₹0.00";
}

function cgToast(t, m, type = "info") {
  if (typeof showToast === "function") showToast(t, m, type);
}

function cgGuard() {
  if (!CareNestAPI.isLoggedIn()) {
    cgToast("Caregiver Sign-In Required", "Sign in as caregiver@carenest.org to manage live data.", "info");
    return false;
  }
  return true;
}

function cgUpdateHeader() {
  const u = CareNestAPI.getUser();
  if (!u) return;
  document.querySelectorAll("header .dropdown button span.fw-semibold").forEach((el) => {
    el.textContent = u.full_name || u.email;
  });
  document.querySelectorAll('a[href$="login.html"]').forEach((a) => {
    if (a.textContent.toLowerCase().includes("sign out")) {
      a.addEventListener("click", () => CareNestAPI.clearSession());
    }
  });
}

async function cgDashboard() {
  if (!cgGuard()) return;
  try {
    const [profRes, bookRes] = await Promise.all([
      CareNestAPI.get("/caregivers/me/profile/"),
      CareNestAPI.get("/bookings/"),
    ]);
    const p = profRes.data?.profile;
    const bookings = bookRes.data?.bookings || [];
    const pending = bookings.filter((b) => b.status === "pending");
    const confirmed = bookings.filter((b) => ["confirmed", "in_progress"].includes(b.status));
    const completed = bookings.filter((b) => b.status === "completed");
    const earned = completed.reduce((s, b) => s + parseFloat(b.pricing?.total || 0), 0);

    const nums = document.querySelectorAll(".stat-card h3");
    if (nums[0]) nums[0].textContent = String(pending.length);
    if (nums[1]) nums[1].textContent = String(confirmed.length);
    if (nums[2]) nums[2].textContent = cgMoney(earned);
    if (nums[3] && p) nums[3].textContent = `${p.average_rating} / 5`;

    const reqLink = document.querySelector('aside a[href="booking_requests.html"]');
    if (reqLink) reqLink.innerHTML = `<i class="bi bi-inbox-fill text-warning"></i> Requests (${pending.length})`;
  } catch (err) {
    cgToast("API Notice", err.message, "warning");
  }
}

async function cgProfile() {
  if (!cgGuard()) return;
  const form = document.querySelector("main form");
  if (!form) return;
  try {
    const [meRes, profRes] = await Promise.all([
      CareNestAPI.get("/accounts/me/"),
      CareNestAPI.get("/caregivers/me/profile/"),
    ]);
    const u = meRes.data?.user || {};
    const p = profRes.data?.profile || {};
    const inputs = form.querySelectorAll('input[type="text"], input[type="email"], input[type="tel"]');
    const nums = form.querySelectorAll('input[type="number"]');
    const bio = form.querySelector("textarea");
    if (inputs[0]) inputs[0].value = u.first_name || "";
    if (inputs[1]) inputs[1].value = u.last_name || "";
    if (inputs[2]) inputs[2].value = u.email || "";
    if (inputs[3]) inputs[3].value = u.phone || "";
    if (inputs[4]) inputs[4].value = p.headline || "";
    if (bio) bio.value = p.bio || "";
    if (nums[0]) nums[0].value = p.hourly_rate || "250.00";
    if (nums[1]) nums[1].value = p.weekend_surcharge || "0.00";
    if (nums[2]) nums[2].value = p.extra_sibling_rate || "0.00";
  } catch (err) {
    cgToast("API Notice", err.message, "warning");
  }

  form.removeAttribute("onsubmit");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const inputs = form.querySelectorAll('input[type="text"], input[type="email"], input[type="tel"]');
    const nums = form.querySelectorAll('input[type="number"]');
    const payload = {
      first_name: inputs[0]?.value.trim(),
      last_name: inputs[1]?.value.trim(),
      email: inputs[2]?.value.trim(),
      phone: inputs[3]?.value.trim(),
      headline: inputs[4]?.value.trim(),
      bio: form.querySelector("textarea")?.value.trim(),
      hourly_rate: nums[0]?.value,
      weekend_surcharge: nums[1]?.value || "0.00",
      extra_sibling_rate: nums[2]?.value || "0.00",
      bank_name: inputs[5]?.value.trim() || "",
    };
    try {
      await CareNestAPI.put("/caregivers/me/profile/", payload);
      cgToast("Profile Saved", "Caregiver profile & rates saved to SQLite!", "success");
    } catch (err) {
      cgToast("Save Failed", err.message, "danger");
    }
  });
}

async function cgSkills() {
  if (!cgGuard()) return;
  const host = document.querySelector("main .container-fluid");
  if (!host) return;
  async function load() {
    try {
      const res = await CareNestAPI.get("/caregivers/me/skills/");
      const skills = res.data?.skills || [];
      let box = document.getElementById("liveSkillsWrap");
      if (!box) {
        box = document.createElement("div");
        box.id = "liveSkillsWrap";
        box.className = "carenest-card p-4 bg-white mb-4";
        host.appendChild(box);
      }
      box.innerHTML = `<h5 class="fw-bold mb-3">Saved Skills in SQLite (${skills.length})</h5>
        <div class="row g-3">${skills.map((s) => `
          <div class="col-md-6">
            <div class="p-3 bg-light rounded-3 border h-100">
              <div class="d-flex justify-content-between align-items-center mb-1">
                <strong>${cgEsc(s.name)}</strong>
                <span class="badge ${s.is_verified ? "bg-success-light text-success" : "bg-primary-light text-primary"}">${s.is_verified ? "Verified" : cgEsc(s.proficiency)}</span>
              </div>
              <small class="text-muted">${cgEsc(s.category)}${s.issuing_body ? ` • ${cgEsc(s.issuing_body)}` : ""}</small>
            </div>
          </div>`).join("") || '<div class="col-12 text-muted small">No skills saved yet.</div>'}</div>`;
    } catch (err) {
      cgToast("API Notice", err.message, "warning");
    }
  }
  load();

  const modalForm = document.querySelector("#addSkillModal form");
  if (modalForm) {
    modalForm.removeAttribute("onsubmit");
    modalForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const selects = modalForm.querySelectorAll("select");
      const name = modalForm.querySelector('input[type="text"]')?.value.trim();
      const profRaw = selects[1]?.value || "Advanced";
      const proficiency = profRaw.includes("Expert") ? "Certified Expert" : profRaw.includes("Advanced") ? "Advanced" : "Experienced";
      const fd = new FormData();
      fd.append("category", selects[0]?.value || "Developmental & Care");
      fd.append("name", name);
      fd.append("proficiency", proficiency);
      const file = modalForm.querySelector('input[type="file"]')?.files?.[0];
      if (file) fd.append("certificate_file", file);
      try {
        await CareNestAPI.post("/caregivers/me/skills/", fd);
        cgToast("Skill Added", `"${name}" saved to SQLite!`, "success");
        bootstrap.Modal.getInstance(document.getElementById("addSkillModal"))?.hide();
        modalForm.reset();
        load();
      } catch (err) {
        cgToast("Add Failed", err.message, "danger");
      }
    });
  }
}

async function cgExperience() {
  if (!cgGuard()) return;
  const feed = document.querySelector("main .d-flex.flex-column.gap-3");
  async function load() {
    if (!feed) return;
    try {
      const res = await CareNestAPI.get("/caregivers/me/experience/");
      const items = res.data?.experience || [];
      if (!items.length) return;
      feed.innerHTML = items.map((x) => `
        <div class="carenest-card p-4 bg-white border-start ${x.is_reference_verified ? "border-success" : "border-primary"} border-4">
          <div class="d-flex justify-content-between align-items-start mb-1">
            <div><h5 class="fw-bold mb-0">${cgEsc(x.job_title)}</h5><span class="text-muted small">${cgEsc(x.employer_name)}</span></div>
            <span class="badge ${x.is_reference_verified ? "bg-success-light text-success" : "bg-light text-dark border"}">${x.is_reference_verified ? "Reference Verified" : "Saved"}</span>
          </div>
          <div class="small text-primary fw-semibold mb-2">${cgEsc(x.start_month)} - ${x.is_current ? "Present" : cgEsc(x.end_month)}</div>
          <p class="small text-muted mb-1">${cgEsc(x.description)}</p>
          ${x.age_groups ? `<span class="badge-skill">${cgEsc(x.age_groups)}</span>` : ""}
        </div>`).join("");
    } catch (err) {
      cgToast("API Notice", err.message, "warning");
    }
  }
  load();

  const modalForm = document.querySelector("#addExpModal form");
  if (modalForm) {
    modalForm.removeAttribute("onsubmit");
    modalForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const texts = modalForm.querySelectorAll('input[type="text"]');
      const months = modalForm.querySelectorAll('input[type="month"]');
      const payload = {
        job_title: texts[0]?.value.trim(),
        employer_name: texts[1]?.value.trim(),
        start_month: months[0]?.value || "2024-01",
        end_month: months[1]?.value || "",
        is_current: !months[1]?.value,
        age_groups: texts[2]?.value.trim() || "",
        description: modalForm.querySelector("textarea")?.value.trim() || "",
      };
      try {
        await CareNestAPI.post("/caregivers/me/experience/", payload);
        cgToast("Experience Saved", "Work history added to SQLite!", "success");
        bootstrap.Modal.getInstance(document.getElementById("addExpModal"))?.hide();
        modalForm.reset();
        load();
      } catch (err) {
        cgToast("Save Failed", err.message, "danger");
      }
    });
  }
}

async function cgLanguages() {
  if (!cgGuard()) return;
  const feed = document.querySelector("main .d-flex.flex-column.gap-3");
  async function load() {
    if (!feed) return;
    try {
      const res = await CareNestAPI.get("/caregivers/me/languages/");
      const langs = res.data?.languages || [];
      if (!langs.length) return;
      feed.innerHTML = langs.map((l) => `
        <div class="carenest-card p-4 bg-white border-start border-primary border-4 d-flex justify-content-between align-items-center">
          <div>
            <h5 class="fw-bold mb-0">${cgEsc(l.language)}</h5>
            <span class="badge bg-primary-light text-primary small">${cgEsc(l.proficiency)}</span>
          </div>
          <span class="small ${l.can_teach_children ? "text-success" : "text-muted"} fw-semibold">
            ${l.can_teach_children ? "Available for child immersion" : "Spoken only"}
          </span>
        </div>`).join("");
    } catch (err) {
      cgToast("API Notice", err.message, "warning");
    }
  }
  load();

  const modalForm = document.querySelector("#addLangModal form");
  if (modalForm) {
    modalForm.removeAttribute("onsubmit");
    modalForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const selects = modalForm.querySelectorAll("select");
      const rawProf = selects[1]?.value || "Conversational";
      const proficiency = rawProf.includes("Native") ? "Native / Bilingual" : rawProf.includes("Fluent") ? "Fluent" : rawProf.includes("Basic") ? "Basic" : "Conversational";
      try {
        await CareNestAPI.post("/caregivers/me/languages/", {
          language: selects[0]?.value,
          proficiency,
          can_teach_children: Boolean(document.getElementById("canTeach")?.checked),
        });
        cgToast("Language Saved", "Language updated in SQLite!", "success");
        bootstrap.Modal.getInstance(document.getElementById("addLangModal"))?.hide();
        load();
      } catch (err) {
        cgToast("Save Failed", err.message, "danger");
      }
    });
  }
}

async function cgLocation() {
  if (!cgGuard()) return;
  const form = document.querySelector("main form");
  if (!form) return;
  try {
    const res = await CareNestAPI.get("/caregivers/me/location/");
    const loc = res.data?.location;
    if (loc) {
      const texts = form.querySelectorAll('input[type="text"]');
      if (texts[0]) texts[0].value = loc.street_address || "";
      if (texts[1]) texts[1].value = loc.apt_unit || "";
      if (texts[2]) texts[2].value = loc.city || "";
      if (texts[3]) texts[3].value = loc.state || "";
      if (texts[4]) texts[4].value = loc.postal_code || "";
      const r = document.getElementById("radiusRange");
      const disp = document.getElementById("radiusDisplay");
      if (r && loc.travel_radius_miles) {
        r.value = loc.travel_radius_miles;
        if (disp) disp.textContent = `Within ${r.value} miles`;
      }
      if (document.getElementById("hasCar")) document.getElementById("hasCar").checked = Boolean(loc.has_vehicle);
      if (document.getElementById("cleanDmv")) document.getElementById("cleanDmv").checked = Boolean(loc.clean_driving_record);
    }
  } catch (err) {
    cgToast("API Notice", err.message, "warning");
  }

  form.removeAttribute("onsubmit");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const texts = form.querySelectorAll('input[type="text"]');
    const nIds = ["downtown", "mission", "noevalley", "marina", "richmond", "sunset"];
    const neighborhoods = nIds.filter((id) => document.getElementById(id)?.checked)
      .map((id) => form.querySelector(`label[for="${id}"]`)?.textContent.trim() || id);
    try {
      await CareNestAPI.put("/caregivers/me/location/", {
        street_address: texts[0]?.value.trim(),
        apt_unit: texts[1]?.value.trim(),
        city: texts[2]?.value.trim(),
        state: texts[3]?.value.trim(),
        postal_code: texts[4]?.value.trim(),
        travel_radius_miles: Number(document.getElementById("radiusRange")?.value || 8),
        has_vehicle: Boolean(document.getElementById("hasCar")?.checked),
        clean_driving_record: Boolean(document.getElementById("cleanDmv")?.checked),
        neighborhoods,
      });
      cgToast("Location Saved", "Travel radius & address updated in SQLite!", "success");
    } catch (err) {
      cgToast("Save Failed", err.message, "danger");
    }
  });
}

async function cgAvailability() {
  if (!cgGuard()) return;
  const days = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
  const slotNames = ["morning", "afternoon", "evening"];
  const rows = document.querySelectorAll("main table tbody tr");

  try {
    const res = await CareNestAPI.get("/caregivers/me/availability/");
    const slotMap = {};
    (res.data?.slots || []).forEach((s) => { slotMap[`${s.day}:${s.slot}`] = s.is_open; });
    rows.forEach((tr, rIdx) => {
      const tds = tr.querySelectorAll("td");
      days.forEach((day, dIdx) => {
        const btn = tds[dIdx + 1]?.querySelector("button.slot-btn");
        if (btn && Object.prototype.hasOwnProperty.call(slotMap, `${day}:${slotNames[rIdx]}`)) {
          const open = slotMap[`${day}:${slotNames[rIdx]}`];
          btn.className = open
            ? "btn btn-sm btn-success w-100 py-2 fw-semibold slot-btn"
            : "btn btn-sm btn-light border text-muted w-100 py-2 slot-btn";
          btn.textContent = open ? "Open" : "Off";
        }
      });
    });
  } catch (err) {
    cgToast("API Notice", err.message, "warning");
  }

  const saveBtn = Array.from(document.querySelectorAll("main button")).find((b) =>
    b.textContent.includes("Save Availability")
  );
  if (saveBtn) {
    saveBtn.removeAttribute("onclick");
    saveBtn.addEventListener("click", async () => {
      const slots = [];
      rows.forEach((tr, rIdx) => {
        const tds = tr.querySelectorAll("td");
        days.forEach((day, dIdx) => {
          const btn = tds[dIdx + 1]?.querySelector("button.slot-btn");
          if (btn) slots.push({ day, slot: slotNames[rIdx], is_open: btn.classList.contains("btn-success") });
        });
      });
      try {
        await CareNestAPI.put("/caregivers/me/availability/", { slots });
        cgToast("Schedule Saved", `Saved ${slots.length} weekly slots to SQLite!`, "success");
      } catch (err) {
        cgToast("Save Failed", err.message, "danger");
      }
    });
  }
}

async function cgVerificationDocs() {
  if (!cgGuard()) return;
  const host = document.querySelector("main .container-fluid");
  async function loadDocs() {
    try {
      const res = await CareNestAPI.get("/caregivers/me/verification/documents/");
      const docs = res.data?.documents || [];
      let box = document.getElementById("liveDocsList");
      if (!box && host) {
        box = document.createElement("div");
        box.id = "liveDocsList";
        box.className = "carenest-card p-4 bg-white";
        host.appendChild(box);
      }
      if (box) {
        box.innerHTML = `<h6 class="fw-bold mb-2">Uploaded Documents in SQLite (${docs.length})</h6>` +
          (docs.length ? docs.map((d) => `<div class="d-flex justify-content-between small p-2 bg-light border rounded mb-2">
            <span><strong>${cgEsc(d.document_type)}</strong> — ${cgEsc(d.filename)}</span>
            <span class="badge ${d.status === "approved" ? "bg-success-light text-success" : "bg-warning-light text-dark"}">${cgEsc(d.status)}</span>
          </div>`).join("") : '<div class="small text-muted">No documents uploaded yet.</div>');
      }
    } catch (err) {
      cgToast("API Notice", err.message, "warning");
    }
  }
  loadDocs();

  const uploadBtn = Array.from(document.querySelectorAll("main button")).find((b) =>
    b.textContent.includes("Upload for Review")
  );
  if (uploadBtn) {
    uploadBtn.removeAttribute("onclick");
    uploadBtn.addEventListener("click", async () => {
      const file = document.getElementById("degreeFile")?.files?.[0];
      if (!file) {
        cgToast("Select File", "Please choose a PDF, JPG, or PNG file first.", "warning");
        return;
      }
      const fd = new FormData();
      fd.append("document_type", "degree");
      fd.append("file", file);
      try {
        await CareNestAPI.post("/caregivers/me/verification/documents/", fd);
        cgToast("Uploaded", "Document saved for admin review!", "success");
        loadDocs();
      } catch (err) {
        cgToast("Upload Failed", err.message, "danger");
      }
    });
  }
}

async function cgVerificationStatus() {
  if (!cgGuard()) return;
  try {
    const res = await CareNestAPI.get("/caregivers/me/verification/status/");
    const d = res.data || {};
    const h3 = document.querySelector("main h3");
    if (h3) {
      h3.textContent = d.status === "approved"
        ? `Verified Status: ${String(d.verification_tier || "").toUpperCase()} Approved`
        : `Verification Status: ${String(d.status || "pending").replace(/_/g, " ")}`;
    }
    const audits = d.audit_history || [];
    const notesBox = document.querySelector("main .carenest-card:last-of-type .p-3");
    if (notesBox && audits.length) {
      notesBox.innerHTML = audits.map((a) => `
        <div class="mb-2"><strong>${cgEsc(a.decision)}</strong> (${cgEsc(a.created_at.slice(0, 10))}): ${cgEsc(a.remarks || "No remarks.")}</div>
      `).join("");
    }
  } catch (err) {
    cgToast("API Notice", err.message, "warning");
  }
}

async function cgBookingRequests() {
  if (!cgGuard()) return;
  const list = document.querySelector("main .d-flex.flex-column.gap-3");
  if (!list) return;
  async function load() {
    try {
      const res = await CareNestAPI.get("/bookings/?status=pending");
      const items = res.data?.bookings || [];
      if (!items.length) {
        list.innerHTML = '<div class="carenest-card p-4 bg-white text-center text-muted">No pending booking requests right now.</div>';
        return;
      }
      list.innerHTML = items.map((b) => `
        <div class="carenest-card p-4 bg-white shadow-sm border-start border-warning border-5">
          <div class="row align-items-center g-3">
            <div class="col-md">
              <h5 class="fw-bold mb-1">${cgEsc(b.parent_name)} <small class="text-muted fw-normal">Ref: #${cgEsc(b.booking_ref)}</small></h5>
              <div class="small text-muted mb-1">${cgEsc(b.session_date)} • ${cgEsc(b.start_time)} (${cgEsc(b.duration_hours)} hrs) • Child: <strong>${cgEsc(b.child_name)}</strong></div>
              <div class="small text-muted mb-1">${cgEsc(b.location)}</div>
              ${b.instructions ? `<div class="p-2 bg-light rounded border small text-muted">${cgEsc(b.instructions)}</div>` : ""}
            </div>
            <div class="col-md-auto text-md-end">
              <h4 class="fw-bold text-success mb-2">${cgMoney(b.pricing?.total)}</h4>
              <div class="d-flex flex-column gap-2">
                <button class="btn btn-success btn-sm fw-bold" data-act="accept" data-ref="${cgEsc(b.booking_ref)}">Accept Booking</button>
                <button class="btn btn-outline-danger btn-sm" data-act="decline" data-ref="${cgEsc(b.booking_ref)}">Decline</button>
              </div>
            </div>
          </div>
        </div>`).join("");
      list.querySelectorAll("[data-act]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CareNestAPI.post(`/bookings/${encodeURIComponent(btn.dataset.ref)}/${btn.dataset.act}/`, {});
            cgToast("Updated", `Booking #${btn.dataset.ref} ${btn.dataset.act}ed in SQLite!`, btn.dataset.act === "accept" ? "success" : "warning");
            load();
          } catch (err) {
            cgToast("Action Failed", err.message, "danger");
          }
        });
      });
    } catch (err) {
      cgToast("API Notice", err.message, "warning");
    }
  }
  load();
}

async function cgMyBookings() {
  if (!cgGuard()) return;
  const list = document.querySelector("main .d-flex.flex-column.gap-3");
  if (!list) return;
  async function load() {
    try {
      const res = await CareNestAPI.get("/bookings/");
      const items = res.data?.bookings || [];
      if (!items.length) {
        list.innerHTML = '<div class="carenest-card p-4 bg-white text-center text-muted">No scheduled bookings yet.</div>';
        return;
      }
      list.innerHTML = items.map((b) => `
        <div class="carenest-card p-4 bg-white shadow-sm">
          <div class="row align-items-center g-3">
            <div class="col-md">
              <div class="d-flex flex-wrap align-items-center gap-2 mb-1">
                <h5 class="fw-bold mb-0">${cgEsc(b.parent_name)}</h5>
                <span class="badge bg-primary-light text-primary">${cgEsc(b.status.replace(/_/g, " "))}</span>
                <span class="text-muted small">Ref: #${cgEsc(b.booking_ref)}</span>
              </div>
              <div class="small text-muted">${cgEsc(b.session_date)} • ${cgEsc(b.start_time)} (${cgEsc(b.duration_hours)} hrs) • Child: <strong>${cgEsc(b.child_name)}</strong></div>
              <div class="small text-muted">${cgEsc(b.location)} • Escrow: ${cgEsc(b.escrow_status)}</div>
            </div>
            <div class="col-md-auto text-md-end">
              <h4 class="fw-bold text-success mb-2">${cgMoney(b.pricing?.total)}</h4>
              <div class="d-flex flex-column gap-2">
                ${b.status === "confirmed" ? `<button class="btn btn-primary btn-sm" data-act="start" data-ref="${cgEsc(b.booking_ref)}">Start Session</button>` : ""}
                ${["confirmed", "in_progress"].includes(b.status) ? `<button class="btn btn-outline-success btn-sm" data-act="complete" data-ref="${cgEsc(b.booking_ref)}">Mark Completed</button>` : ""}
              </div>
            </div>
          </div>
        </div>`).join("");
      list.querySelectorAll("[data-act]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CareNestAPI.post(`/bookings/${encodeURIComponent(btn.dataset.ref)}/${btn.dataset.act}/`, {});
            cgToast("Session Updated", `Booking #${btn.dataset.ref} marked via '${btn.dataset.act}'.`, "success");
            load();
          } catch (err) {
            cgToast("Action Failed", err.message, "danger");
          }
        });
      });
    } catch (err) {
      cgToast("API Notice", err.message, "warning");
    }
  }
  load();
}

async function cgReviews() {
  if (!cgGuard()) return;
  const feed = document.querySelector("main .d-flex.flex-column.gap-3");
  if (!feed) return;
  let activeReplyReviewId = null;

  try {
    const profRes = await CareNestAPI.get("/caregivers/me/profile/");
    const cgId = profRes.data?.profile?.id;
    const avgEl = document.querySelector("main h1.display-3");
    if (avgEl && profRes.data?.profile) avgEl.textContent = profRes.data.profile.average_rating;
    const res = await CareNestAPI.get(`/reviews/?caregiver_id=${encodeURIComponent(cgId)}`);
    const items = res.data?.reviews || [];
    if (!items.length) {
      feed.innerHTML = '<div class="carenest-card p-4 bg-white text-center text-muted">No published reviews yet.</div>';
      return;
    }
    feed.innerHTML = items.map((r) => `
      <div class="carenest-card p-4 bg-white">
        <div class="d-flex justify-content-between mb-1">
          <strong>${cgEsc(r.author_name)}</strong>
          <span class="badge-verified"><i class="bi bi-check2-circle"></i> Verified Genuine</span>
        </div>
        <div class="text-warning small mb-1">${"★".repeat(r.rating)}${"☆".repeat(5 - r.rating)}</div>
        <p class="small text-muted mb-2">"${cgEsc(r.comment)}"</p>
        ${r.caregiver_reply
          ? `<div class="p-3 bg-light rounded border-start border-primary border-3 ms-4 small"><strong>Your Reply:</strong> ${cgEsc(r.caregiver_reply)}</div>`
          : `<button class="btn btn-outline-primary btn-sm" data-reply-id="${cgEsc(r.id)}" data-bs-toggle="modal" data-bs-target="#replyModal">Reply</button>`}
      </div>`).join("");

    feed.querySelectorAll("[data-reply-id]").forEach((btn) => {
      btn.addEventListener("click", () => { activeReplyReviewId = btn.dataset.replyId; });
    });
  } catch (err) {
    cgToast("API Notice", err.message, "warning");
  }

  const replyForm = document.querySelector("#replyModal form");
  if (replyForm) {
    replyForm.removeAttribute("onsubmit");
    replyForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!activeReplyReviewId) return;
      const text = replyForm.querySelector("textarea")?.value.trim();
      try {
        await CareNestAPI.post(`/reviews/${encodeURIComponent(activeReplyReviewId)}/reply/`, { reply_text: text });
        cgToast("Reply Published", "Saved to SQLite!", "success");
        bootstrap.Modal.getInstance(document.getElementById("replyModal"))?.hide();
        cgReviews();
      } catch (err) {
        cgToast("Reply Failed", err.message, "danger");
      }
    });
  }
}

window.addEventListener("DOMContentLoaded", () => {
  cgUpdateHeader();
  const path = window.location.pathname.toLowerCase();
  if (path.endsWith("/caregiver/dashboard.html")) cgDashboard();
  else if (path.endsWith("/caregiver/profile.html")) cgProfile();
  else if (path.endsWith("/caregiver/skills.html")) cgSkills();
  else if (path.endsWith("/caregiver/experience.html")) cgExperience();
  else if (path.endsWith("/caregiver/languages.html")) cgLanguages();
  else if (path.endsWith("/caregiver/location.html")) cgLocation();
  else if (path.endsWith("/caregiver/availability.html")) cgAvailability();
  else if (path.endsWith("/caregiver/verification_documents.html")) cgVerificationDocs();
  else if (path.endsWith("/caregiver/verification_status.html")) cgVerificationStatus();
  else if (path.endsWith("/caregiver/booking_requests.html")) cgBookingRequests();
  else if (path.endsWith("/caregiver/my_bookings.html")) cgMyBookings();
  else if (path.endsWith("/caregiver/reviews.html")) cgReviews();
});
