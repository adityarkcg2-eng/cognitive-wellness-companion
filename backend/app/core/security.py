import logging
from dataclasses import dataclass
from pathlib import Path

import firebase_admin
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials as firebase_credentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.wellness import User

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Verified identity extracted from Firebase ID token or mock mode."""

    firebase_uid: str
    email: str
    full_name: str
    role: str = "student"


def _ensure_firebase_initialized() -> None:
    """Lazily initialize the Firebase Admin SDK when real auth is enabled."""
    if firebase_admin._apps:
        return

    cred_path = settings.FIREBASE_CREDENTIALS_PATH.strip()
    if cred_path:
        resolved = Path(cred_path)
        if not resolved.exists():
            raise RuntimeError(
                f"FIREBASE_CREDENTIALS_PATH not found at '{resolved}'. "
                "Provide a valid service account JSON or enable USE_MOCK_AUTH=true."
            )
        cred = firebase_credentials.Certificate(str(resolved))
        firebase_admin.initialize_app(cred)
    else:
        # Falls back to GOOGLE_APPLICATION_CREDENTIALS or ADC in cloud environments.
        firebase_admin.initialize_app()


def verify_bearer_token(token: str) -> AuthenticatedPrincipal:
    """Verify a Firebase ID token and map claims to AuthenticatedPrincipal."""
    _ensure_firebase_initialized()
    try:
        decoded = firebase_auth.verify_id_token(token, check_revoked=False)
    except Exception as exc:
        logger.warning("Firebase token verification failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    uid = decoded.get("uid") or decoded.get("sub")
    if not uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token missing subject identifier.",
        )

    email = decoded.get("email") or f"{uid}@student.local"
    full_name = decoded.get("name") or email.split("@")[0]
    role = decoded.get("role", "student")
    return AuthenticatedPrincipal(
        firebase_uid=uid,
        email=email,
        full_name=full_name,
        role=role,
    )


def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedPrincipal:
    """Resolve the caller's identity via mock bypass or Firebase Admin SDK."""
    if settings.USE_MOCK_AUTH:
        return AuthenticatedPrincipal(
            firebase_uid=settings.MOCK_USER_UID,
            email=settings.MOCK_USER_EMAIL,
            full_name=settings.MOCK_USER_NAME,
            role="student",
        )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return verify_bearer_token(credentials.credentials)


def get_current_user(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
) -> User:
    """Fetch the local User record or auto-provision on first authenticated call."""
    stmt = select(User).where(User.firebase_uid == principal.firebase_uid)
    user = db.scalar(stmt)
    if user is not None:
        return user

    user = User(
        firebase_uid=principal.firebase_uid,
        email=principal.email,
        full_name=principal.full_name,
        consent_ref_id=None,
        role=principal.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
