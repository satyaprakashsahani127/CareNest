# CareNest — AI-Powered Smart Childcare Platform

CareNest connects parents with background-verified caregivers using a **Django 5 + Django REST Framework** backend, **SQLite** relational database, **Bootstrap 5.3** multi-portal frontend (40 pages), and **scikit-learn** AI/NLP services.

---

## Project Architecture

```text
C:\Users\Dell\CareNest\
├── requirements.txt                  # Python dependencies (Django, DRF, SimpleJWT, scikit-learn, numpy)
├── .env.example                      # Local environment variable template
├── .gitignore
├── README.md
├── frontend/                         # Phase 1: 40 responsive HTML/Bootstrap 5.3 pages + shared assets
│   ├── index.html                    # Redirects / -> public/index.html
│   ├── css/style.css
│   ├── js/
│   │   ├── api.js                    # Shared fetch + JWT API client (http://127.0.0.1:8000/api)
│   │   └── main.js                   # UI utilities (toasts, star picker, sidebar toggle)
│   ├── components/                   # Reusable navbar & footer
│   ├── public/                       # 7 pages: Home, About, Features, How It Works, Contact, Login, Register
│   ├── parent/                       # 11 pages: Dashboard, Profile, Child Req, Search, Listing, Profile, AI Recs, Booking, My Bookings, Reviews, Chatbot
│   ├── caregiver/                    # 12 pages: Dashboard, Profile, Skills, Experience, Languages, Location, Availability, Docs, Status, Requests, Schedule, Reviews
│   └── admin/                        # 10 pages: Dashboard, Users, Caregivers, Verifications, Bookings, Reviews, Suspicious Reviews, Chatbot KB, Reports, Monitoring
└── backend/                          # Phases 2–5: Django REST API, ORM & AI/NLP engines
    ├── manage.py
    ├── carenest_backend/             # Settings, root URLs, JWT/RBAC permissions, uniform responses & exception handler
    ├── ai_engine/                    # Phase 5: Live scikit-learn ML/NLP modules
    │   ├── recommender.py            # hybrid-tfidf-v1.0 (Content + Collaborative + Cold-Start Fallback)
    │   ├── fake_review_detector.py   # nlp-spam-tfidf-v1.0 (TF-IDF + LogisticRegression + Linguistic Rules)
    │   └── chatbot_engine.py         # chatbot-tfidf-v1.0 (TF-IDF + Cosine Similarity over SQLite KB)
    └── apps/
        ├── accounts/                 # User (email auth, roles), ParentProfile, CaregiverProfile, seed command, tests
        ├── caregivers/               # Skills, Experience, Languages, Availability, TimeOff, Verification docs & audit logs
        ├── bookings/                 # ChildRequirement, Booking (authoritative pricing & escrow lifecycle)
        ├── reviews/                  # Review (NLP scoring & rating aggregates), ReviewFlag
        ├── chatbot/                  # ChatbotIntent (admin-editable KB), ChatMessageLog
        ├── recommendations/          # RecommendationLog & matching endpoints
        └── admin_panel/              # Admin KPIs, moderation, verification decisions, reports & runtime monitoring
```

---

## Quick Start (Local Development)

### 1. First-Time Setup
```powershell
cd C:\Users\Dell\CareNest
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env

cd backend
..\.venv\Scripts\python manage.py migrate
..\.venv\Scripts\python manage.py seed_carenest
```

### 2. Run Backend & Frontend (2 Terminals)

**Terminal 1 — Django REST API (`http://127.0.0.1:8000`):**
```powershell
cd C:\Users\Dell\CareNest\backend
..\.venv\Scripts\python manage.py runserver
```

**Terminal 2 — Static Frontend (`http://127.0.0.1:5500`):**
```powershell
cd C:\Users\Dell\CareNest\frontend
..\.venv\Scripts\python -m http.server 5500 --bind 127.0.0.1
```

Then open **`http://127.0.0.1:5500/`** (auto-redirects to `public/index.html`).

---

## Local Dev Demo Accounts

All seeded accounts use password **`password123`** *(development only — change before any deployment)*:

| Role | Email | Portal Entry |
|---|---|---|
| **Parent** | `parent@carenest.org` | `http://127.0.0.1:5500/public/login.html` → Parent tab |
| **Parent** | `rohan.deshmukh@example.com` | Parent tab |
| **Caregiver** | `caregiver@carenest.org` | Caregiver tab (Neha Verma — Tier 3 Verified) |
| **Caregiver** | `meera.iyer@example.com` | Caregiver tab (Tier 3 Verified) |
| **Caregiver** | `arjun.mehta@example.com` | Caregiver tab (Tier 3 Verified) |
| **Caregiver** | `kavya.nair@example.com` | Pending verification (hidden from public search) |
| **Admin** | `admin@carenest.org` | Admin tab & `http://127.0.0.1:8000/admin/` |

---

## Key API Endpoints (44 Domain Routes)

- **System:** `GET /` · `GET /api/health/` · `GET /admin/`
- **Accounts (`/api/accounts/`):** `POST register/`, `POST login/`, `POST logout/`, `GET/PATCH me/`, `POST password-reset/`, `POST token/`, `POST token/refresh/`, `POST token/verify/`
- **Caregivers (`/api/caregivers/`):** `GET search/`, `GET <id>/`, `GET/PUT me/profile/`, `GET/POST me/skills/`, `GET/POST me/experience/`, `GET/POST me/languages/`, `GET/PUT me/location/`, `GET/PUT me/availability/`, `GET/POST me/verification/documents/`, `GET me/verification/status/`
- **Bookings (`/api/bookings/`):** `GET/POST child-requirements/`, `POST quote/`, `GET/POST /`, `GET <booking_ref>/`, `POST <booking_ref>/<accept|decline|reschedule|cancel|start|complete>/`
- **Reviews (`/api/reviews/`):** `GET/POST /`, `POST scan/`, `GET suspicious/`, `POST <id>/reply/`, `POST <id>/flag/`, `POST <id>/moderate/`
- **Chatbot (`/api/chatbot/`):** `POST message/`, `GET/POST knowledge-base/`, `POST simulate/`
- **Recommendations (`/api/recommendations/`):** `GET status/`, `POST match/`
- **Admin Panel (`/api/admin-panel/` — `IsAdminRole`):** `GET dashboard/`, `GET users/`, `POST users/<id>/status/`, `GET caregivers/`, `POST caregivers/<id>/visibility/`, `GET verifications/`, `POST verifications/<id>/decision/`, `GET bookings/`, `GET reports/`, `GET monitoring/`

---

## AI / NLP Modules (`backend/ai_engine/`)

1. **Hybrid Caregiver Recommender (`hybrid-tfidf-v1.0`):**
   Combines `TfidfVectorizer` (unigrams/bigrams) + cosine similarity over child requirements and caregiver profiles (plus budget, city, and verification tier bonuses) with user-based collaborative filtering over verified parent ratings. Automatically falls back to **100% content weighting** on cold-start pairs.
2. **Fake Review NLP Detector (`nlp-spam-tfidf-v1.0`):**
   Blends a `TfidfVectorizer` + `LogisticRegression` classifier with interpretable rules (`repetitive_keyword_burst`, `promotional_spam_keywords`, `sentiment_rating_contradiction`, `excessively_short_review`, `excessive_caps_or_punctuation`). Suspicious reviews are automatically flagged for admin moderation without affecting public ratings.
3. **Childcare Chatbot NLP (`chatbot-tfidf-v1.0`):**
   Matches incoming queries against active SQLite `ChatbotIntent` entries via TF-IDF + cosine similarity (no restart needed after KB edits), applying a `0.20` confidence threshold with a safe fallback response.

---

## Automated Tests

```powershell
cd C:\Users\Dell\CareNest\backend
..\.venv\Scripts\python manage.py test -v 2
```

Runs 9 isolated integration tests (in-memory SQLite, leaving `db.sqlite3` untouched) verifying auth/RBAC, duplicate/admin registration guards, tokenized caregiver search, authoritative server-side booking pricing & escrow transitions, NLP review auto-flagging, chatbot matching/fallback, hybrid recommendations/cold-start, and admin verification audit logs.

---

## Development Roadmap Status

- [x] **Phase 0:** Environment Setup
- [x] **Phase 1:** Frontend Coding (40 pages + shared CSS/JS/components)
- [x] **Phase 2:** Backend Coding (Django 5 + DRF + JWT + RBAC + 44 routes)
- [x] **Phase 3:** Database Development (17 ORM models, migrations, idempotent seed script)
- [x] **Phase 4:** Frontend-Backend Integration (live SQLite persistence + CORS + `api.js` + wired key pages)
- [x] **Phase 5:** AI Features (Hybrid Recommender, Fake Review NLP, Chatbot NLP)
- [x] **Phase 6:** Testing & Debugging (9/9 passing, 0 warnings)
- [ ] **Phase 7:** User Testing (optional live browser walkthrough once servers are restarted)
- [x] **Phase 8:** Final Improvements & Documentation (`README.md`)

> **Production Note:** Before any public deployment, set a strong random `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=False`, configure HTTPS and PostgreSQL, replace dev demo passwords, and serve via a production WSGI/ASGI server (e.g., Gunicorn/Uvicorn) instead of `runserver`.
