"""Facts about the request being served, for code too deep to be handed them."""
from contextvars import ContextVar

# The caller's IP, so every audit event records it (FR-SEC-003). None outside a request, e.g. in the worker.
current_ip: ContextVar[str | None] = ContextVar("current_ip", default=None)
