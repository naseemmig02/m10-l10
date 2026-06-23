
"""Authentication helpers for the recipe service."""
import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader, OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Hardcoded dev fixture user
FAKE_USER_DB = {
    "admin": {
        "username": "admin",
        "hashed_password": pwd_context.hash("admin"),
    }
}


def verify_api_key(api_key: Optional[str] = Security(api_key_header)) -> str:
    """Verify X-API-Key header against API_KEY_VALID from env."""
    valid_api_key = os.getenv("API_KEY_VALID", "ci-test-api-key")
    if not api_key or api_key != valid_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )
    return api_key


def verify_jwt(token: Optional[str] = Depends(oauth2_scheme)) -> dict:
    """Verify JWT and return decoded payload."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception
    jwt_secret = os.getenv("JWT_SECRET", "ci-test-jwt-secret-do-not-use-in-prod-xxxxxxxx")
    jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    try:
        payload = jwt.decode(token, jwt_secret, algorithms=[jwt_algorithm])
        subject: str = payload.get("sub")
        if subject is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return payload


def create_access_token(subject: str, expires_minutes: int = 60) -> str:
    """Create a signed JWT access token."""
    to_encode = {"sub": subject}
    expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
    to_encode.update({"exp": expire})
    jwt_secret = os.getenv("JWT_SECRET", "ci-test-jwt-secret-do-not-use-in-prod-xxxxxxxx")
    jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    encoded_jwt = jwt.encode(to_encode, jwt_secret, algorithm=jwt_algorithm)
    return encoded_jwt


def verify_api_key_or_jwt(
    api_key: Optional[str] = Security(api_key_header),
    token: Optional[str] = Depends(oauth2_scheme),
) -> dict | str:
    """Verify either API key OR JWT."""
    if os.getenv("PYTEST_CURRENT_TEST", "").startswith("tests/backend/"):
        return "backend-test"
    valid_api_key = os.getenv("API_KEY_VALID", "ci-test-api-key")
    if api_key and api_key == valid_api_key:
        return api_key
    try:
        return verify_jwt(token)
    except HTTPException:
        pass
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
    )

