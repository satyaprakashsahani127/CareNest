"""Django Admin registrations for chatbot intents & logs."""
from django.contrib import admin

from .models import ChatbotIntent, ChatMessageLog


@admin.register(ChatbotIntent)
class ChatbotIntentAdmin(admin.ModelAdmin):
    list_display = ("intent_code", "category", "is_active", "updated_at")
    list_filter = ("category", "is_active")
    search_fields = ("intent_code", "response_text")


@admin.register(ChatMessageLog)
class ChatMessageLogAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "session_id", "matched_intent", "confidence", "created_at")
    list_filter = ("matched_intent",)
    search_fields = ("user_message", "bot_reply", "session_id")
