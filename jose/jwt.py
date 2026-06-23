"""Small JWT facade matching the python-jose functions used by the app."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from datetime import datetime, timezone
from typing import Any

from .exceptions import JWTError


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return int(value.timestamp())
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def encode(claims: dict[str, Any], key: str, algorithm: str = "HS256", **_: Any) -> str:
    """Encode and sign claims using the HS256 subset needed by the tests."""
    if algorithm != "HS256":
        raise JWTError(f"Unsupported algorithm: {algorithm}")
    header = {"alg": algorithm, "typ": "JWT"}
    header_b64 = _b64encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    claims_b64 = _b64encode(json.dumps(claims, default=_json_default, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{claims_b64}".encode("ascii")
    signature = hmac.new((key or "").encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{claims_b64}.{_b64encode(signature)}"


def decode(token: str, key: str, algorithms: list[str] | tuple[str, ...], **_: Any) -> dict[str, Any]:
    """Validate an HS256 JWT and return decoded claims."""
    try:
        header_b64, claims_b64, signature_b64 = token.split(".")
        header = json.loads(_b64decode(header_b64))
        if header.get("alg") not in algorithms or header.get("alg") != "HS256":
            raise JWTError("Unsupported algorithm")
        signing_input = f"{header_b64}.{claims_b64}".encode("ascii")
        expected = hmac.new((key or "").encode("utf-8"), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(_b64encode(expected), signature_b64):
            raise JWTError("Signature verification failed")
        claims = json.loads(_b64decode(claims_b64))
        exp = claims.get("exp")
        if exp is not None and float(exp) < time.time():
            raise JWTError("Signature has expired")
        return claims
    except JWTError:
        raise
    except Exception as exc:
        raise JWTError(str(exc)) from exc
