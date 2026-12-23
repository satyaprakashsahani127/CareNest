"""URL routes for the chatbot app."""
from django.urls import path

from .views import ChatbotMessageView, ChatbotSimulateView, KnowledgeBaseView

urlpatterns = [
    path("message/", ChatbotMessageView.as_view(), name="chatbot-message"),
    path("knowledge-base/", KnowledgeBaseView.as_view(), name="chatbot-kb"),
    path("simulate/", ChatbotSimulateView.as_view(), name="chatbot-simulate"),
]
