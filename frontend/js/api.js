/**
 * CareNest Shared REST API Client (Phase 4: Frontend-Backend Integration)
 * Connects the static HTML/Bootstrap frontend to the Django DRF backend.
 */
const CareNestAPI = (() => {
  const BASE_URL = "http://127.0.0.1:8000/api";
  const ACCESS_KEY = "carenest_access_token";
  const REFRESH_KEY = "carenest_refresh_token";
  const USER_KEY = "carenest_user";

  function getAccessToken() {
    return localStorage.getItem(ACCESS_KEY);
  }

  function getUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function isLoggedIn() {
    return Boolean(getAccessToken());
  }

  function saveSession(tokens, user) {
    if (tokens && tokens.access) localStorage.setItem(ACCESS_KEY, tokens.access);
    if (tokens && tokens.refresh) localStorage.setItem(REFRESH_KEY, tokens.refresh);
    if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USER_KEY);
  }

  async function request(path, options = {}) {
    const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
    const token = getAccessToken();
    if (token && !headers.Authorization) {
      headers.Authorization = `Bearer ${token}`;
    }

    const config = Object.assign({}, options, { headers });
    if (config.body && typeof config.body !== "string" && !(config.body instanceof FormData)) {
      config.body = JSON.stringify(config.body);
    }
    if (config.body instanceof FormData) {
      delete config.headers["Content-Type"];
    }

    let response;
    try {
      response = await fetch(`${BASE_URL}${path}`, config);
    } catch {
      throw new Error("Cannot reach CareNest API server at http://127.0.0.1:8000. Make sure Django runserver is active.");
    }

    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }

    if (!response.ok || (payload && payload.success === false)) {
      const msg = (payload && payload.message) || `Request failed (${response.status})`;
      const err = new Error(msg);
      err.status = response.status;
      err.errors = payload ? payload.errors : null;
      throw err;
    }

    return payload;
  }

  const AVATAR_MAP = {
    "neha verma": "../images/neha_verma.jpg",
    "meera iyer": "../images/meera_iyer.jpg",
    "arjun mehta": "../images/arjun_mehta.jpg",
    "kavya nair": "../images/kavya_nair.jpg",
    "priya sharma": "../images/priya_sharma.jpg",
    "rohan deshmukh": "../images/rohan_deshmukh.jpg",
    "rajesh kapoor": "../images/rajesh_kapoor.jpg",
    "sunita patel": "../images/sunita_patel.jpg",
    "suresh gupta": "../images/suresh_gupta.jpg",
    "vikram joshi": "../images/vikram_joshi.jpg",
  };

  function getAvatar(fullName) {
    const key = String(fullName || "").trim().toLowerCase();
    return AVATAR_MAP[key] || "../images/neha_verma.jpg";
  }

  return {
    BASE_URL,
    getAccessToken,
    getUser,
    isLoggedIn,
    saveSession,
    clearSession,
    getAvatar,
    get: (path) => request(path, { method: "GET" }),
    post: (path, body) => request(path, { method: "POST", body }),
    put: (path, body) => request(path, { method: "PUT", body }),
    patch: (path, body) => request(path, { method: "PATCH", body }),
  };
})();
