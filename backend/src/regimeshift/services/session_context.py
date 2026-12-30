"""Reuse already downloaded scanner tapes. No extra market requests."""

from datetime import UTC, datetime

from regimeshift.config import Settings
from regimeshift.domain.session_context import SessionContext, session_context
from regimeshift.services.opportunity_board import LOCK, STATES, credential_key


def read_session_context(settings: Settings, symbol: str) -> SessionContext:
    with LOCK:
        state = STATES.get(credential_key(settings))
        if state is None or symbol not in state.minutes or state.snapshot.status == "unavailable":
            return SessionContext(
                symbol=symbol, source="Scanner", reason="No scanner tape available"
            )
        sessions = list(state.sessions)
        points = list(state.minutes[symbol])
        source = state.provider.source
    return session_context(symbol, source, points, sessions, datetime.now(UTC))
