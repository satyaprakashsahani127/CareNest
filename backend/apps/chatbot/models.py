"""Chatbot knowledge base & conversation log ORM models (Phase 3 - Task 3)."""
from django.conf import settings
from django.db import models


class ChatbotIntent(models.Model):
    """Configurable FAQ intent and training utterances for the NLP chatbot."""

    intent_code = models.CharField(max_length=80, unique=True, db_index=True)
    category = models.CharField(max_length=80)
    training_phrases = models.JSONField(default=list)
    response_text = models.TextField()
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "intent_code"]
        verbose_name = "Chatbot Intent"
        verbose_name_plural = "Chatbot Intents"

    def __str__(self):
        return f"{self.intent_code} ({self.category})"


class ChatMessageLog(models.Model):
    """Conversation history log for chatbot evaluation and support audits."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="chat_logs",
    )
    session_id = models.CharField(max_length=64, blank=True, db_index=True)
    user_message = models.TextField()
    matched_intent = models.ForeignKey(
        ChatbotIntent,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="matched_logs",
    )
    confidence = models.FloatField(null=True, blank=True)
    bot_reply = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Chat Message Log"
        verbose_name_plural = "Chat Message Logs"

    def __str__(self):
        return f"ChatLog#{self.pk} ({self.matched_intent or 'unmatched'})"
