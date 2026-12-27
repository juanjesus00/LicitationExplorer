from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class PlanLimitError(APIException):
    """Límite de plan alcanzado. Se devuelve 402 con mensaje y CTA."""

    status_code = status.HTTP_402_PAYMENT_REQUIRED
    default_code = "plan_limit"
    default_detail = "Ha alcanzado el límite de su plan."

    def __init__(self, detail=None):
        super().__init__(detail or self.default_detail)


def custom_exception_handler(exc, context):
    """Errores estructurados: {"error": {"code", "message", "details"}}."""
    response = exception_handler(exc, context)
    if response is None:
        return None
    details = response.data
    message = "Error en la petición."
    if isinstance(details, dict) and "detail" in details:
        message = str(details["detail"])
    elif isinstance(details, list) and details:
        message = str(details[0])
    code = getattr(exc, "default_code", "error")
    response.data = {
        "error": {
            "code": str(code),
            "message": message,
            "details": details if isinstance(details, dict) and "detail" not in details else None,
        }
    }
    return response
