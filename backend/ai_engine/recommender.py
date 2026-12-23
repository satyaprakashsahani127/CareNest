"""Hybrid Caregiver Recommendation Engine (Phase 5 - Task 1).

Combines:
1. Content-Based Filtering: scikit-learn TF-IDF + Cosine Similarity over child
   requirements, caregiver skills/languages/bio/experience, plus structured
   budget, location, and skill-overlap signals.
2. Collaborative Filtering: User-Caregiver rating matrix similarity with
   automatic cold-start fallback when no historical ratings exist.
"""
from decimal import Decimal

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MODEL_VERSION = "hybrid-tfidf-v1.0"


def _build_caregiver_document(profile):
    """Build normalized text corpus entry for one CaregiverProfile."""
    parts = [
        profile.headline or "",
        profile.bio or "",
        profile.years_experience or "",
        profile.user.city or "",
        profile.user.state or "",
        " ".join(profile.neighborhoods or []),
        " ".join(s.name for s in profile.skills.all()),
        " ".join(s.category for s in profile.skills.all()),
        " ".join(l.language for l in profile.languages.all()),
        " ".join(e.age_groups for e in profile.experiences.all()),
        " ".join(e.description for e in profile.experiences.all()),
    ]
    return " ".join(parts).strip()


def _build_query_document(child_req, params):
    """Build normalized query document from ChildRequirement + request filters."""
    parts = []
    if child_req:
        parts.extend(
            [
                child_req.age_category or "",
                " ".join(child_req.health_conditions or []),
                child_req.special_instructions or "",
                " ".join(child_req.required_certifications or []),
                child_req.language_preference or "",
                "arts crafts outdoor creative play" if child_req.creative_play else "",
                child_req.typical_schedule or "",
            ]
        )
    if params.get("required_skills"):
        parts.append(" ".join(params["required_skills"]))
    if params.get("location"):
        parts.append(params["location"])
    text = " ".join(p for p in parts if p).strip()
    return text or "childcare infant toddler cpr verified safety"


def _build_match_reasons(profile, child_req, params):
    """Generate honest, data-backed explanations for why a caregiver matched."""
    reasons = []
    skill_names = [s.name for s in profile.skills.all()]
    skill_blob = " ".join(skill_names).lower()

    if any("cpr" in s.lower() or "first aid" in s.lower() for s in skill_names):
        reasons.append("Certified in Pediatric CPR & First Aid.")

    if child_req:
        if any("allerg" in c.lower() for c in (child_req.health_conditions or [])):
            if "allerg" in skill_blob or "inhaler" in skill_blob:
                reasons.append("Trained in food allergy & inhaler safety protocols.")
        if child_req.language_preference:
            lang_pref = child_req.language_preference.lower()
            matched_langs = [
                l.language for l in profile.languages.all() if l.language.lower() in lang_pref
            ]
            if matched_langs:
                reasons.append(f"Speaks {', '.join(matched_langs)} matching family preference.")

    req_skills = params.get("required_skills") or []
    matched_req = [
        rs for rs in req_skills if rs.lower() in skill_blob or rs.lower() in (profile.headline or "").lower()
    ]
    if matched_req:
        reasons.append(f"Matches requested skills: {', '.join(matched_req)}.")

    max_rate = params.get("max_hourly_rate")
    if max_rate is None and child_req:
        max_rate = child_req.max_hourly_rate
    if max_rate is not None and profile.hourly_rate <= Decimal(str(max_rate)):
        reasons.append(f"Within budget at ₹{profile.hourly_rate}/hr (max ₹{Decimal(str(max_rate)):.2f}/hr).")

    loc = (params.get("location") or "").split(",")[0].strip().lower()
    if loc and loc in (profile.user.city or "").lower():
        reasons.append(f"Located in {profile.user.city}, {profile.user.state}.")

    if profile.verification_tier == "tier_3":
        reasons.append("Tier 3 Gold verified background and credentials.")

    if not reasons:
        reasons.append("Verified caregiver matching general safety and availability criteria.")
    return reasons[:4]


def _compute_collaborative_scores(parent_user, profiles, reviews):
    """Compute collaborative scores [0..1] per caregiver_id via cosine similarity."""
    if not reviews:
        return {}, True

    user_ids = sorted({r.author_id for r in reviews})
    cg_ids = sorted({p.pk for p in profiles})
    if not user_ids or not cg_ids:
        return {}, True

    u_idx = {uid: i for i, uid in enumerate(user_ids)}
    c_idx = {cid: i for i, cid in enumerate(cg_ids)}
    matrix = np.zeros((len(user_ids), len(cg_ids)), dtype=float)

    for r in reviews:
        if r.caregiver_id in c_idx and r.author_id in u_idx:
            matrix[u_idx[r.author_id], c_idx[r.caregiver_id]] = float(r.rating) / 5.0

    # If the requesting parent exists in the rating matrix, use user-based cosine similarity
    if parent_user and parent_user.pk in u_idx and len(user_ids) >= 2:
        sim_vec = cosine_similarity(matrix[u_idx[parent_user.pk] : u_idx[parent_user.pk] + 1], matrix)[0]
        scores = {}
        for p in profiles:
            col = matrix[:, c_idx[p.pk]]
            # Exclude zero (unrated) entries when computing weighted similarity
            rated_mask = col > 0
            weights = sim_vec * rated_mask
            denom = np.sum(np.abs(weights))
            if denom > 0:
                scores[p.pk] = float(np.clip(np.sum(weights * col) / denom, 0.0, 1.0))
        if scores:
            return scores, False

    # Fallback: smoothed global verified review average for caregivers that have reviews
    scores = {}
    for p in profiles:
        if p.review_count and p.review_count > 0:
            scores[p.pk] = float(np.clip(float(p.average_rating) / 5.0, 0.0, 1.0))
    return scores, len(scores) == 0


def rank_caregivers(profiles, reviews, child_req=None, parent_user=None, params=None):
    """Rank CaregiverProfile objects using Hybrid Content + Collaborative scoring."""
    params = params or {}
    profiles = list(profiles)
    if not profiles:
        return []

    base_cw = float(params.get("content_weight", 0.6))
    base_collab_w = float(params.get("collaborative_weight", 0.4))
    top_k = int(params.get("top_k", 10))

    # 1. Content-Based TF-IDF Cosine Similarity
    query_doc = _build_query_document(child_req, params)
    cg_docs = [_build_caregiver_document(p) for p in profiles]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf_matrix = vectorizer.fit_transform([query_doc] + cg_docs)
    raw_tfidf_sims = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:])[0]

    max_rate = params.get("max_hourly_rate")
    if max_rate is None and child_req:
        max_rate = child_req.max_hourly_rate
    location_city = (params.get("location") or "").split(",")[0].strip().lower()

    content_scores = {}
    for p, tfidf_sim in zip(profiles, raw_tfidf_sims):
        score = 0.60 * float(tfidf_sim)

        # Structured budget bonus
        if max_rate is not None:
            if p.hourly_rate <= Decimal(str(max_rate)):
                score += 0.20
            else:
                # Gentle penalty proportional to over-budget amount (INR scale)
                over = float(p.hourly_rate - Decimal(str(max_rate)))
                score += max(0.0, 0.20 - over * 0.002)
        else:
            score += 0.15

        # Location city match bonus
        if location_city:
            if location_city in (p.user.city or "").lower():
                score += 0.10
        else:
            score += 0.10

        # Verification tier trust boost
        if p.verification_tier == "tier_3":
            score += 0.10
        elif p.verification_tier == "tier_2":
            score += 0.07
        elif p.verification_tier == "tier_1":
            score += 0.04

        content_scores[p.pk] = float(np.clip(score, 0.0, 1.0))

    # 2. Collaborative Filtering (with automatic cold-start fallback)
    collab_scores, global_cold_start = _compute_collaborative_scores(parent_user, profiles, reviews)

    ranked = []
    for p in profiles:
        cs = content_scores[p.pk]
        if global_cold_start or p.pk not in collab_scores:
            # Cold-start: 100% weight on verified content attributes
            eff_cw, eff_colw = 1.0, 0.0
            cols = None
            hybrid = cs
            cold_start = True
        else:
            eff_cw, eff_colw = base_cw, base_collab_w
            cols = collab_scores[p.pk]
            hybrid = eff_cw * cs + eff_colw * cols
            cold_start = False

        ranked.append(
            {
                "caregiver_id": p.pk,
                "full_name": p.user.full_name,
                "headline": p.headline,
                "city": p.user.city,
                "state": p.user.state,
                "hourly_rate": str(p.hourly_rate),
                "average_rating": str(p.average_rating),
                "review_count": p.review_count,
                "verification_tier": p.verification_tier,
                "skills": [s.name for s in p.skills.all()],
                "languages": [l.language for l in p.languages.all()],
                "hybrid_score": round(hybrid, 4),
                "match_percent": int(round(hybrid * 100)),
                "content_score": round(cs, 4),
                "collaborative_score": round(cols, 4) if cols is not None else None,
                "effective_weights": {"content": eff_cw, "collaborative": eff_colw},
                "cold_start_fallback": cold_start,
                "match_reasons": _build_match_reasons(p, child_req, params),
            }
        )

    ranked.sort(key=lambda item: (-item["hybrid_score"], -float(item["average_rating"]), float(item["hourly_rate"])))
    return ranked[:top_k]
