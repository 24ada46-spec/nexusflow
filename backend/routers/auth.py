from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend import models, schemas, auth
import random

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(response: Response, payload: schemas.UserRegister, db: Session = Depends(get_db)):
    # Check if email is already taken
    existing_user = db.query(models.User).filter(models.User.email == payload.email.lower()).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email address already registered"
        )

    # Hash password and create user
    password_hash = auth.get_password_hash(payload.password)
    user = models.User(
        name=payload.name,
        email=payload.email.lower(),
        password_hash=password_hash,
        status="ACTIVE"
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    workspace_id = ""
    # Process Workspace Invite code if provided
    if payload.inviteCode:
        workspace = db.query(models.Workspace).filter(models.Workspace.invite_code == payload.inviteCode).first()
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid workspace invite code"
            )
        
        workspace_id = workspace.id
        # Add as MEMBER
        member = models.WorkspaceMember(
            workspace_id=workspace_id,
            user_id=user.id,
            role="MEMBER",
            department="Engineering"
        )
        db.add(member)
        db.commit()

        # Log activity
        log = models.ActivityLog(
            description=f"{user.name} joined workspace via invite code",
            action_type="AUTH",
            user_id=user.id,
            workspace_id=workspace_id
        )
        db.add(log)
        db.commit()
    else:
        # Create default organization & workspace
        org = models.Organization(name=f"{user.name}'s Corp")
        db.add(org)
        db.commit()
        db.refresh(org)

        random_invite = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=6))
        workspace = models.Workspace(
            name=f"{user.name}'s Workspace",
            invite_code=f"NEXUS-{random_invite}",
            organization_id=org.id
        )
        db.add(workspace)
        db.commit()
        db.refresh(workspace)

        workspace_id = workspace.id
        # Add as OWNER
        member = models.WorkspaceMember(
            workspace_id=workspace_id,
            user_id=user.id,
            role="OWNER",
            department="Management"
        )
        db.add(member)

        # Create welcome message in general channel
        welcome_message = models.Message(
            content=f"Welcome to {workspace.name}! Plan your sprints, create tasks, and use AI features.",
            channel_name="general",
            sender_id=user.id,
            workspace_id=workspace_id
        )
        db.add(welcome_message)
        db.commit()

        # Log activity
        log = models.ActivityLog(
            description=f"{user.name} registered and created workspace '{workspace.name}'",
            action_type="AUTH",
            user_id=user.id,
            workspace_id=workspace_id
        )
        db.add(log)
        db.commit()

    # Generate JWT and set HTTP-only cookie
    token = auth.create_access_token({"user_id": user.id, "email": user.email, "name": user.name})
    response.set_cookie(
        key="session",
        value=token,
        httponly=True,
        secure=False, # Set to True in production
        samesite="lax",
        max_age=60 * 60 * 24 * 7 # 7 days
    )

    return {
        "success": True,
        "data": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "workspace_id": workspace_id
        }
    }

@router.post("/login")
async def login(response: Response, payload: schemas.UserLogin, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email.lower()).first()
    if not user or not auth.verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if user.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended"
        )

    # Fetch default workspace ID
    membership = db.query(models.WorkspaceMember).filter(models.WorkspaceMember.user_id == user.id).first()
    default_workspace_id = membership.workspace_id if membership else ""

    # Generate JWT and set HTTP-only cookie
    token = auth.create_access_token({"user_id": user.id, "email": user.email, "name": user.name})
    response.set_cookie(
        key="session",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=60 * 60 * 24 * 7
    )

    # Log login action
    if default_workspace_id:
        log = models.ActivityLog(
            description=f"{user.name} logged in successfully",
            action_type="AUTH",
            user_id=user.id,
            workspace_id=default_workspace_id
        )
        db.add(log)
        db.commit()

    return {
        "success": True,
        "data": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "workspace_id": default_workspace_id
        }
    }

@router.post("/logout")
async def logout(response: Response, user: models.User = Depends(auth.get_current_user)):
    response.delete_cookie("session")
    return {"success": True, "message": "Logged out successfully"}

@router.get("/me")
async def get_me(user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    # Prepare response data with workspaces info
    workspaces = []
    for m in user.memberships:
        workspaces.append({
            "id": m.workspace.id,
            "name": m.workspace.name,
            "logo_url": m.workspace.logo_url,
            "invite_code": m.workspace.invite_code,
            "role": m.role,
            "department": m.department
        })

    return {
        "success": True,
        "data": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "avatar_url": user.avatar_url,
            "department": user.department,
            "status": user.status,
            "workspaces": workspaces
        }
    }
