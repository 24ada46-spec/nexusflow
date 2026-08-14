from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend import models, schemas, auth

router = APIRouter(prefix="/workspace", tags=["Workspaces"])

@router.get("/{workspace_id}/members")
async def get_members(
    workspace_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    # Verify requesting user is a member of the workspace
    auth.check_workspace_member(workspace_id, user, db)

    memberships = db.query(models.WorkspaceMember).filter(
        models.WorkspaceMember.workspace_id == workspace_id
    ).all()

    result = []
    for m in memberships:
        result.append({
            "membership_id": m.id,
            "user_id": m.user.id,
            "name": m.user.name,
            "email": m.user.email,
            "avatar_url": m.user.avatar_url,
            "role": m.role,
            "department": m.department
        })
    return {"success": True, "data": result}

@router.post("/{workspace_id}/members/invite")
async def invite_member(
    workspace_id: str,
    payload: schemas.WorkspaceMemberInvite,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    # Check permissions (only OWNER or ADMIN can invite)
    auth.require_workspace_roles(workspace_id, ["OWNER", "ADMIN"], user, db)

    # Check if user exists
    target_user = db.query(models.User).filter(models.User.email == payload.email.lower()).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with email '{payload.email}' not found on NexusFlow."
        )

    # Check if already a member
    existing = db.query(models.WorkspaceMember).filter(
        models.WorkspaceMember.workspace_id == workspace_id,
        models.WorkspaceMember.user_id == target_user.id
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this workspace"
        )

    # Create workspace member entry
    new_member = models.WorkspaceMember(
        workspace_id=workspace_id,
        user_id=target_user.id,
        role=payload.role,
        department=payload.department
    )
    db.add(new_member)
    db.commit()

    # Log action
    log = models.ActivityLog(
        description=f"{user.name} invited {target_user.name} as {payload.role}",
        action_type="UPDATE",
        user_id=user.id,
        workspace_id=workspace_id
    )
    db.add(log)
    db.commit()

    # Create notification for target user
    workspace = db.query(models.Workspace).filter(models.Workspace.id == workspace_id).first()
    notification = models.Notification(
        title="Workspace Invitation",
        message=f"You have been added to the workspace '{workspace.name}' by {user.name} as {payload.role}.",
        type="INFO",
        user_id=target_user.id,
        workspace_id=workspace_id
    )
    db.add(notification)
    db.commit()

    return {"success": True, "message": "User added to workspace successfully"}

@router.patch("/{workspace_id}/members/{member_user_id}")
async def update_member(
    workspace_id: str,
    member_user_id: str,
    payload: schemas.WorkspaceMemberUpdate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    # Only OWNER or ADMIN can change roles
    auth.require_workspace_roles(workspace_id, ["OWNER", "ADMIN"], user, db)

    # Find the membership
    member = db.query(models.WorkspaceMember).filter(
        models.WorkspaceMember.workspace_id == workspace_id,
        models.WorkspaceMember.user_id == member_user_id
    ).first()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace member entry not found"
        )

    # Prevent removing the workspace OWNER
    if member.role == "OWNER" and payload.role != "OWNER":
        # Check if they are trying to demote the owner
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The workspace owner's role cannot be downgraded. Transfer ownership first."
        )

    # Apply changes
    member.role = payload.role
    if payload.department is not None:
        member.department = payload.department
    
    db.commit()

    # Log action
    log = models.ActivityLog(
        description=f"{user.name} updated role of {member.user.name} to {payload.role}",
        action_type="UPDATE",
        user_id=user.id,
        workspace_id=workspace_id
    )
    db.add(log)
    db.commit()

    return {"success": True, "message": "Workspace member updated successfully"}

@router.delete("/{workspace_id}/members/{member_user_id}")
async def remove_member(
    workspace_id: str,
    member_user_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    # Only OWNER or ADMIN can remove members
    auth.require_workspace_roles(workspace_id, ["OWNER", "ADMIN"], user, db)

    member = db.query(models.WorkspaceMember).filter(
        models.WorkspaceMember.workspace_id == workspace_id,
        models.WorkspaceMember.user_id == member_user_id
    ).first()

    if not member:
        raise HTTPException(status_code=404, detail="Workspace member not found")

    if member.role == "OWNER":
        raise HTTPException(status_code=403, detail="Cannot remove the workspace OWNER.")

    db.delete(member)
    db.commit()

    return {"success": True, "message": "Member removed from workspace successfully"}
