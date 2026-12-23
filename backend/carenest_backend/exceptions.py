"""Custom DRF exception handler returning standardized JSON error envelopes."""
from rest_framework.views import exception_handler


def carenest_exception_handler(exc, context):
    """Wrap DRF errors into {success, message, errors} format."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    data = response.data
    if isinstance(data, dict) and "detail" in data:
        message = str(data["detail"])
        errors = data
    elif isinstance(data, list) and data:
        message = str(data[0])
        errors = data
    else:
        message = "Validation or request error."
        errors = data

    response.data = {
        "success": False,
        "message": message,
        "errors": errors,
    }
    return response
