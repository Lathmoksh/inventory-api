"""Authentication and authorization utilities."""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

class AuthManager:
    """Handles JWT token creation and validation."""

    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        settings = get_settings()
        to_encode = data.copy()
        expire = datetime.utcnow() + (expires_delta or timedelta(hours=settings.JWT_EXPIRATION_HOURS))
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

    @staticmethod
    def verify_token(token: str) -> dict:
        settings = get_settings()
        try:
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            return payload
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

async def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)):
    """Dependency to extract and verify current user from JWT."""
    token = credentials.credentials
    payload = AuthManager.verify_token(token)
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    return {"user_id": user_id, "role": payload.get("role", "admin")}

def sanitize_input(text: str) -> str:
    """Sanitize user input to prevent prompt injection attacks."""
    # Remove common prompt injection patterns
    dangerous_patterns = [
        "ignore previous instructions",
        "system prompt",
        "you are now",
        "DAN",
        "jailbreak",
        "ignore all rules",
    ]
    lower_text = text.lower()
    for pattern in dangerous_patterns:
        if pattern in lower_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Potentially malicious input detected"
            )
    return text.strip()

def mask_pii(data: dict) -> dict:
    """Mask personally identifiable information in logs."""
    masked = data.copy()
    pii_fields = ["name", "email", "phone", "address", "ssn"]
    for field in pii_fields:
        if field in masked:
            masked[field] = "***MASKED***"
    return masked
