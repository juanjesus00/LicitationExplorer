import logging

from .models import AuditEvent

logger = logging.getLogger("audit")


def audit(actor, action, company=None, target="", data=None):
    """Registra una acción sensible. No guarda contraseñas ni tokens."""
    AuditEvent.objects.create(actor=actor if getattr(actor, "is_authenticated", False) else None,
                              company=company, action=action, target=str(target), data=data or {})
    logger.info("audit action=%s company=%s", action, getattr(company, "id", None))
