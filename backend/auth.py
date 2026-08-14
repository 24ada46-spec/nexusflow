import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import jwt
import bcrypt
from fastapi import Request, HTTPException, Depends
from sqlalchemy.orm import Session
from backend.database import get_db
from backend import models

# JWT configuration
JWT_SECRET = os.getenv("JWT_SECRET", "nexusflow-super-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 7

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode('utf-8'),
            hashed_password.encode('utf-8')
        )
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    # Hash password using raw bcrypt
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None

# Dependency to fetch currently authenticated user from HTTP-Only cookie
def get_current_user(request: Request, db: Session = Depends(get_db)) -> models.User:
    token = request.cookies.get("session")
    
    # Fallback to Authorization Header if cookies are disabled
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Authentication session missing",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Session has expired or is invalid",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid session structure")
        
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="Authorized user no longer exists")
        
    if user.status != "ACTIVE":
        raise HTTPException(status_code=403, detail="User account is suspended")
        
    return user

# Helper to verify workspace access & return member role
def check_workspace_member(workspace_id: str, user: models.User, db: Session) -> models.WorkspaceMember:
    member = db.query(models.WorkspaceMember).filter(
        models.WorkspaceMember.workspace_id == workspace_id,
        models.WorkspaceMember.user_id == user.id
    ).first()
    
    if not member:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this workspace"
        )
    return member

# Helper for Role-Based Access Control (RBAC) validations
def require_workspace_roles(workspace_id: str, allowed_roles: list[str], user: models.User, db: Session):
    member = check_workspace_member(workspace_id, user, db)
    if member.role not in allowed_roles:
        raise HTTPException(
            status_code=403,
            detail="Access denied: Insufficient workspace permissions"
        )
    return member
