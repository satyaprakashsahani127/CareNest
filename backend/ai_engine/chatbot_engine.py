"""NLP Intent-Matching Childcare Chatbot Engine (Phase 5 - Task 3).

Matches user queries against active SQLite ChatbotIntent training phrases using
scikit-learn TF-IDF + Cosine Similarity with confidence thresholding.
"""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ENGINE_VERSION = "chatbot-tfidf-v1.1"
CONFIDENCE_THRESHOLD = 0.20

_NORMALIZE_MAP = {
    "verify": "verification",
    "verified": "verification",
    "verifying": "verification",
    "backgrounds": "background",
    "screening": "background",
    "checks": "check",
    "cancellations": "cancel",
    "cancellation": "cancel",
    "canceling": "cancel",
    "refunds": "refund",
    "refunded": "refund",
    "allergies": "allergy",
    "allergic": "allergy",
    "babysitters": "babysitter",
    "sitters": "babysitter",
    "caregivers": "caregiver",
    "nannies": "nanny",
    "bookings": "booking",
    "book": "booking",
    "reviews": "review",
    "fake": "spam",
    "suspicious": "spam",
    "detect": "detection",
}


def _normalize_text(text):
    """Lightweight domain stem normalization so word variants match reliably."""
    tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
    return " ".join(_NORMALIZE_MAP.get(t, t) for t in tokens)

FALLBACK_REPLY = (
    "I'm not completely sure about that yet. Try asking about background checks, "
    "cancellations & refunds, allergy/inhaler safety, AI matching, booking steps, "
    "or first-time sitter prep - or contact CareNest support."
)


def match_intent(query, intents):
    """Return best matching ChatbotIntent, confidence [0..1], and reply."""
    cleaned = (query or "").strip()
    intents = list(intents)

    if not cleaned or not intents:
        return {
            "intent_obj": None,
            "intent_code": None,
            "category": None,
            "confidence": 0.0,
            "reply": FALLBACK_REPLY,
            "engine_version": ENGINE_VERSION,
        }

    # Build one document per training phrase (plus one summary doc per intent)
    corpus = []
    phrase_to_intent = []
    for intent in intents:
        code_words = intent.intent_code.replace("_", " ")
        for phrase in (intent.training_phrases or []):
            corpus.append(_normalize_text(f"{phrase} {code_words}"))
            phrase_to_intent.append(intent)
        # Ensure intent is matchable even if training_phrases is sparse
        corpus.append(_normalize_text(f"{code_words} {intent.category} {intent.response_text[:120]}"))
        phrase_to_intent.append(intent)

    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    matrix = vectorizer.fit_transform([_normalize_text(cleaned)] + corpus)
    sims = cosine_similarity(matrix[0:1], matrix[1:])[0]

    best_idx = int(sims.argmax())
    best_score = float(sims[best_idx])

    if best_score < CONFIDENCE_THRESHOLD:
        return {
            "intent_obj": None,
            "intent_code": None,
            "category": None,
            "confidence": round(best_score, 4),
            "reply": FALLBACK_REPLY,
            "engine_version": ENGINE_VERSION,
        }

    matched = phrase_to_intent[best_idx]
    return {
        "intent_obj": matched,
        "intent_code": matched.intent_code,
        "category": matched.category,
        "confidence": round(best_score, 4),
        "reply": matched.response_text,
        "engine_version": ENGINE_VERSION,
    }
