"""DRF API views for the chatbot app powered by ai_engine.chatbot_engine."""
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from ai_engine.chatbot_engine import match_intent
from carenest_backend.permissions import IsAdminRole
from carenest_backend.responses import api_error, api_success

from .models import ChatbotIntent, ChatMessageLog
from .serializers import ChatMessageSerializer, KnowledgeBaseIntentSerializer


class ChatbotMessageView(APIView):
    """POST /api/chatbot/message/ — TF-IDF NLP intent matching + DB logging."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ChatMessageSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Please enter a valid message.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        query = serializer.validated_data["message"]
        session_id = serializer.validated_data.get("session_id", "")
        intents = ChatbotIntent.objects.filter(is_active=True)
        result = match_intent(query, intents)

        log = ChatMessageLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            session_id=session_id,
            user_message=query,
            matched_intent=result["intent_obj"],
            confidence=result["confidence"],
            bot_reply=result["reply"],
        )
        return api_success(
            data={
                "log_id": log.pk,
                "query": query,
                "session_id": session_id or None,
                "intent": result["intent_code"],
                "category": result["category"],
                "confidence": result["confidence"],
                "reply": result["reply"],
                "engine_version": result["engine_version"],
            },
            message="Chatbot response generated.",
        )


class KnowledgeBaseView(APIView):
    """GET/POST /api/chatbot/knowledge-base/ — Manage FAQ intents in SQLite."""

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAdminRole()]

    def get(self, request):
        intents = list(
            ChatbotIntent.objects.filter(is_active=True).values(
                "id",
                "intent_code",
                "category",
                "training_phrases",
                "response_text",
                "updated_at",
            )
        )
        return api_success(data={"intents": intents, "total": len(intents), "persisted": True})

    def post(self, request):
        serializer = KnowledgeBaseIntentSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Intent validation failed.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        data = serializer.validated_data
        intent, _ = ChatbotIntent.objects.update_or_create(
            intent_code=data["intent_code"],
            defaults={
                "category": data["category"],
                "training_phrases": data["training_phrases"],
                "response_text": data["response_text"],
                "is_active": True,
            },
        )
        return api_success(
            data={"id": intent.pk, "intent": data, "persisted": True},
            message="Chatbot intent saved to database.",
            status_code=status.HTTP_201_CREATED,
        )


class ChatbotSimulateView(APIView):
    """POST /api/chatbot/simulate/ — Admin intent inference test console."""

    permission_classes = [IsAdminRole]

    def post(self, request):
        serializer = ChatMessageSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error(
                message="Invalid test query.",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        intents = ChatbotIntent.objects.filter(is_active=True)
        result = match_intent(serializer.validated_data["message"], intents)
        return api_success(
            data={
                "query": serializer.validated_data["message"],
                "predicted_intent": result["intent_code"],
                "category": result["category"],
                "confidence": result["confidence"],
                "resolved_answer": result["reply"],
                "kb_intent_count": intents.count(),
                "engine_version": result["engine_version"],
            },
            message="NLP simulation completed.",
        )
