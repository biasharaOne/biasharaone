import contextvars
from typing import Any

# Context variable to hold audit metadata (user, ip, etc.)
# This is thread-safe and async-safe.
audit_context: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "audit_context",
    default=None,
)


def set_audit_context(user=None, ip_address=None, user_agent=None):
    """Sets the current audit context."""
    audit_context.set(
        {
            "user": user,
            "ip_address": ip_address,
            "user_agent": user_agent,
        },
    )


def getattr_audit_context(name: str, default: Any = None) -> Any:
    """Retrieves an attribute from the audit context."""
    return (audit_context.get() or {}).get(name, default)


def clear_audit_context():
    """Clears the current audit context."""
    audit_context.set(None)
