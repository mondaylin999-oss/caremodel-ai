import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.deps import get_current_user, user_org_ids
from app.models import Organization, OrganizationMember, User
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.security import create_access_token, hash_password, verify_password
from app.services.audit import write_audit

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "organization"


@router.post("/register", response_model=TokenResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(email=payload.email.lower(), hashed_password=hash_password(payload.password), full_name=payload.full_name)
    db.add(user)
    db.flush()
    base = _slug(payload.organization_name)
    slug = base
    i = 1
    while db.query(Organization).filter(Organization.slug == slug).first():
        i += 1
        slug = f"{base}-{i}"
    org = Organization(name=payload.organization_name, slug=slug)
    db.add(org)
    db.flush()
    db.add(OrganizationMember(organization_id=org.id, user_id=user.id, role="owner"))
    write_audit(db, action="auth.register", organization_id=org.id, user_id=user.id, resource_type="user", resource_id=user.id)
    db.commit()
    return TokenResponse(access_token=create_access_token(user.id))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.email == payload.email.lower()).one_or_none()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    org_ids = user_org_ids(db, user)
    write_audit(db, action="auth.login", organization_id=org_ids[0] if org_ids else None, user_id=user.id, resource_type="user", resource_id=user.id)
    db.commit()
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UserOut:
    settings = get_settings()
    membership = db.query(OrganizationMember).filter(OrganizationMember.user_id == user.id).first()
    org = db.get(Organization, membership.organization_id) if membership else None
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        organization_id=org.id if org else None,
        organization_name=org.name if org else None,
        demo_mode=not settings.live_llm_configured,
        live_llm_configured=settings.live_llm_configured,
    )
