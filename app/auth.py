import hashlib
import hmac
from dataclasses import dataclass

from app.config import get_settings

PUBLIC_TEAM = "all"


@dataclass(frozen=True)
class Principal:
    """The caller. The team always comes from the API key, never from request text."""

    team: str
    key_id: str  # short hash prefix, safe to log

    @property
    def allowed_teams(self) -> frozenset[str]:
        return frozenset({self.team, PUBLIC_TEAM})


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class KeyStore:
    def __init__(self, spec: str):
        # hash -> (team, revoked)
        self._entries: dict[str, tuple[str, bool]] = {}
        self._raw_keys: list[str] = []
        for item in filter(None, (p.strip() for p in spec.split(","))):
            parts = item.split(":")
            if len(parts) < 2:
                continue
            key, team = parts[0], parts[1].strip().lower()
            revoked = len(parts) > 2 and parts[2].strip().lower() == "revoked"
            self._entries[hash_key(key)] = (team, revoked)
            self._raw_keys.append(key)

    def authenticate(self, raw: str | None) -> Principal | None:
        if not raw:
            return None
        digest = hash_key(raw)
        found: Principal | None = None
        # Compare against every entry so timing does not depend on which key matched.
        for known, (team, revoked) in self._entries.items():
            if hmac.compare_digest(known, digest) and not revoked:
                found = Principal(team=team, key_id=digest[:8])
        return found

    def redact(self, text: str) -> str:
        """Remove any configured raw key that appears inside free text (e.g. a query)."""
        for key in self._raw_keys:
            if key and key in text:
                text = text.replace(key, "[REDACTED]")
        return text


_store: KeyStore | None = None


def get_key_store() -> KeyStore:
    global _store
    if _store is None:
        _store = KeyStore(get_settings().api_keys)
    return _store


def reset_key_store() -> None:
    global _store
    _store = None


def extract_api_key(headers) -> str | None:
    """Read the key from `X-API-Key` or `Authorization: Bearer <key>`."""
    key = headers.get("x-api-key")
    if key:
        return key.strip()
    auth = headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None
