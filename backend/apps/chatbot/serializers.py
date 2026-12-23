"""DRF serializers for the chatbot app (parent chatbot & admin KB)."""
from rest_framework import serializers

KB_CATEGORIES = (
    "Safety & Verification",
    "Bookings & Payments",
    "AI Algorithms",
    "Childcare & First Aid Advice",
)


class ChatMessageSerializer(serializers.Serializer):
    """Validates an incoming parent question to the childcare assistant."""

    message = serializers.CharField(min_length=1, max_length=1000)
    session_id = serializers.CharField(max_length=64, required=False, allow_blank=True)


class KnowledgeBaseIntentSerializer(serializers.Serializer):
    """Validates creating or updating a chatbot intent (admin/chatbot_kb.html)."""

    intent_code = serializers.RegexField(
        regex=r"^[a-z0-9_]+$",
        max_length=80,
        error_messages={"invalid": "Use lowercase letters, digits, and underscores only."},
    )
    category = serializers.ChoiceField(choices=KB_CATEGORIES)
    training_phrases = serializers.ListField(
        child=serializers.CharField(max_length=300),
        min_length=1,
    )
    response_text = serializers.CharField(min_length=5, max_length=2000)
