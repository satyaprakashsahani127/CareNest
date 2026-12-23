"""Fake Review Detection NLP Classifier (Phase 5 - Task 2).

Combines a scikit-learn TF-IDF + LogisticRegression text classifier (trained on
a labeled childcare-domain review seed corpus) with interpretable linguistic
anomaly rules (keyword repetition, promotional spam, sentiment-rating conflict).
"""
import inspect
import re
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

MODEL_VERSION = "nlp-spam-tfidf-v1.0"

# Seed labeled dataset (label: 0 = genuine, 1 = suspicious/spam)
_TRAINING_SAMPLES = [
    # Genuine parent childcare reviews (0)
    ("Neha was punctual, warm with our toddler Aarav, and followed his nut & food allergy notes carefully.", 0),
    ("Arjun engaged our kids with creative arts, helped with math homework, and kept us updated.", 0),
    ("Meera spoke gently in Hindi with our infant Ananya and logged every bottle feeding and nap.", 0),
    ("Very dependable babysitter who arrived ten minutes early and handled bedtime routines calmly.", 0),
    ("She prepared nut-free snacks, checked the inhaler & allergy kit location upon arrival, and communicated clearly.", 0),
    ("Our preschooler loved building blocks and reading picture books all afternoon. Will book again.", 0),
    ("Great with newborns, practiced safe sleep positioning, and sent reassuring text updates.", 0),
    ("Slightly late due to traffic by five minutes, otherwise attentive, patient, and responsible.", 0),
    ("Followed our speech therapy cues consistently and made our son feel completely comfortable.", 0),
    ("Trustworthy caregiver with strong CPR training and calm handling of toddler tantrums.", 0),
    ("We appreciated the detailed summary of lunch, diaper changes, and outdoor park playtime.", 0),
    ("Kind and organized sitter. Our six year old completed all reading practice happily.", 0),
    # Suspicious / spam / contradictory reviews (1)
    ("best best good best service fast book now best great super best", 1),
    ("amazing service click here http://spam-link.example cheap babysitter discount code now", 1),
    ("terrible awful worst experience loved it so much amazing five stars book now", 1),
    ("good good good good good great great best best fast book", 1),
    ("free money promo code cheap nanny call whatsapp now best best", 1),
    ("hire me cheap rate contact telegram fast best sitter ever ever ever", 1),
    ("worst horrible unsafe never again five stars super fantastic amazing", 1),
    ("buy followers discount offer www.fake-promo.test click fast now", 1),
    ("ok good nice best best top top #1 best service fast fast", 1),
    ("very good very good very good very good very good recommend", 1),
    ("awful bad terrible hated everything wonderful awesome perfect five stars", 1),
    ("spam bot review copy paste best childcare website promo link", 1),
]

_SPAM_KEYWORDS = (
    "book now",
    "click here",
    "promo code",
    "discount code",
    "whatsapp",
    "telegram",
    "http://",
    "https://",
    "www.",
)

_NEGATIVE_WORDS = {
    "terrible", "awful", "worst", "horrible", "unsafe", "hated", "scam", "rude", "dangerous",
}
_POSITIVE_WORDS = {
    "amazing", "wonderful", "fantastic", "excellent", "loved", "perfect", "outstanding", "awesome",
}

_MODEL_PIPELINE = None


def _get_model():
    """Lazily train and cache the TF-IDF + LogisticRegression classifier."""
    global _MODEL_PIPELINE
    if _MODEL_PIPELINE is None:
        texts = [t for t, _ in _TRAINING_SAMPLES]
        labels = [y for _, y in _TRAINING_SAMPLES]
        lr_kwargs = (
            {"alpha": 0.5, "max_iter": 500}
            if "alpha" in inspect.signature(LogisticRegression).parameters
            else {"C": 2.0, "max_iter": 500}
        )
        pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)),
                ("clf", LogisticRegression(**lr_kwargs)),
            ]
        )
        pipeline.fit(texts, labels)
        _MODEL_PIPELINE = pipeline
    return _MODEL_PIPELINE


def analyze_review(text, rating=5):
    """Evaluate a review comment and return authenticity score + anomaly flags."""
    cleaned = (text or "").strip()
    lower = cleaned.lower()
    tokens = re.findall(r"[a-z]+", lower)
    rating = int(rating) if rating is not None else 5

    flags = []
    rule_risk = 0.0

    # 1. Length check
    if len(tokens) < 4:
        flags.append("excessively_short_review")
        rule_risk += 0.25

    # 2. Repetitive keyword burst check
    if len(tokens) >= 6:
        unique_ratio = len(set(tokens)) / len(tokens)
        top_count = Counter(tokens).most_common(1)[0][1]
        if unique_ratio < 0.55 or top_count >= 3:
            flags.append("repetitive_keyword_burst")
            rule_risk += 0.45

    # 3. Promotional / external spam indicators
    if any(kw in lower for kw in _SPAM_KEYWORDS):
        flags.append("promotional_spam_keywords")
        rule_risk += 0.45

    # 4. Sentiment-rating contradiction
    token_set = set(tokens)
    has_neg = bool(token_set & _NEGATIVE_WORDS)
    has_pos = bool(token_set & _POSITIVE_WORDS)
    if (has_neg and has_pos) or (has_neg and rating >= 4) or (has_pos and rating <= 2):
        flags.append("sentiment_rating_contradiction")
        rule_risk += 0.40

    # 5. Punctuation / uppercase shouting check
    alpha_chars = [c for c in cleaned if c.isalpha()]
    if len(alpha_chars) >= 12:
        upper_ratio = sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)
        if upper_ratio > 0.70 or "!!!" in cleaned:
            flags.append("excessive_caps_or_punctuation")
            rule_risk += 0.20

    # ML probability from TF-IDF + LogisticRegression
    model = _get_model()
    ml_spam_prob = float(model.predict_proba([cleaned])[0][1])

    # Blend ML probability and rule signals conservatively (capped at 1.0)
    combined_spam_prob = min(1.0, max(ml_spam_prob, 0.45 * ml_spam_prob + 0.55 * min(1.0, rule_risk)))
    is_suspicious = combined_spam_prob >= 0.55 or len(flags) >= 2 or "promotional_spam_keywords" in flags
    authenticity_score = round(max(0.0, 1.0 - combined_spam_prob), 4)

    return {
        "is_suspicious": bool(is_suspicious),
        "authenticity_score": authenticity_score,
        "spam_probability": round(combined_spam_prob, 4),
        "ml_spam_probability": round(ml_spam_prob, 4),
        "flags": flags,
        "model_version": MODEL_VERSION,
    }
