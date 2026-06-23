"""Exceptions compatible with the subset of python-jose used by tests."""


class JWTError(Exception):
    """Raised when a JWT cannot be encoded or decoded."""
