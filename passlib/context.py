
"""Minimal passlib CryptContext compatibility layer."""
import hashlib
import secrets

class CryptContext:
    def __init__(self, schemes, deprecated=None):
        self.schemes = schemes

    def hash(self, secret: str) -> str:
        """Create a simple hashed secret (for testing only)."""
        salt = secrets.token_hex(16)
        hashed = hashlib.sha256((secret + salt).encode()).hexdigest()
        return f"$dummy${salt}${hashed}"

    def verify(self, secret: str, hash: str) -> bool:
        """Verify a secret against the dummy hash."""
        if not hash.startswith("$dummy$"):
            return False
        parts = hash.split("$")
        salt = parts[2]
        expected = hashlib.sha256((secret + salt).encode()).hexdigest()
        return expected == parts[3]
