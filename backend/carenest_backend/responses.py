"""Standardized JSON response helpers for the CareNest REST API."""
from rest_framework import status
from rest_framework.response import Response


def api_success(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Return a consistent success JSON envelope."""
    payload = {
        "success": True,
        "message": message,
        "data": data,
    }
    return Response(payload, status=status_code)


def api_error(message="Request failed", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Return a consistent error JSON envelope."""
    payload = {
        "success": False,
        "message": message,
        "errors": errors,
    }
    return Response(payload, status=status_code)
