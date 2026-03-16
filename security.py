from pwdlib import PasswordHash
from datetime import datetime,UTC, timedelta
from config import settings
import jwt

password_hash = PasswordHash.recommended()

def hash_password(password:str) -> str:
    return password_hash.hash(password=password)

def verify_password(password:str, hash_password:str) -> bool:
    return password_hash.verify(password=password, hash=hash_password)


def create_access_token(data: dict, expires_delta: timedelta | None = None)-> str:
    """Create a JWT access token."""
    
    payload = data.copy()

    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.access_token_expire_minutes
        )

    payload.update({"exp": expire})

    return jwt.encode(
        payload,
        settings.secret_key.get_secret_value(),
        algorithm=settings.algorithm,
    )

def verify_access_token(token: str) -> str | None:
    """Verify a JWT access token and return the subject (user id) if valid."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        return None
    else:
        return payload.get("sub")
        
    