"""Minimal python-jose compatibility layer backed by PyJWT for local tests."""
from . import jwt
from .exceptions import JWTError

__all__ = ["JWTError", "jwt"]
