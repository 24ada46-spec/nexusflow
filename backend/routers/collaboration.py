from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend import models, schemas, auth, ai
from datetime import datetime
from typing import Optional

router = APIRouter(tags=["Collaboration, Dashboard & AI"])

# --- DASHBOARD METRICS ---

@router.get("/workspace/{workspace_id}/dashboard-stats")
async def get_dashboard_stats(
    workspace_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    # Auth check
    auth.check_workspace_member(workspace_id, user, db)

    # Active projects count
    projects = db.query(models.Project).filter(
        models.Project.workspace_id == workspace_id,
        models.Project.status == "ACTIVE"
    ).all()
    active_projects_count = len(projects)

    # Global task statistics in this workspace
    all_workspace_tasks = db.query(models.Task).join(models.Project).filter(
        models.Project.workspace_id == workspace_id
    ).all()

    total_tasks = len(all_workspace_tasks)
    pending_tasks_count = sum(1 for t in all_workspace_tasks if t.status != "COMPLETED")
    completed_tasks_count = sum(1 for t in all_workspace_tasks if t.status == "COMPLETED")
    completion_rate = round((completed_tasks_count / total_tasks * 100) if total_tasks > 0 else 100, 1)

    # Upcoming deadlines (uncompleted tasks with due dates in next 7 days)
    now = datetime.utcnow()
    upcoming_tasks = db.query(models.Task).join(models.Project).filter(
        models.Project.workspace_id == workspace_id,
        models.Task.status != "COMPLETED",
        models.Task.due_date != None,
        models.Task.due_date > now
    ).order_by(models.Task.due_date.asc()).limit(5).all()

    deadlines = []
    for t in upcoming_tasks:
        deadlines.append({
            "task_id": t.id,
            "title": t.title,
            "project_name": t.project.name,
            "due_date": t.due_date.strftime("%Y-%m-%d"),
            "priority": t.priority
        })

    # Workspace-wide active sprints count
    active_sprints_count = db.query(models.Sprint).join(models.Project).filter(
        models.Project.workspace_id == workspace_id,
        models.Sprint.status == "ACTIVE"
    ).count()

    # Calculation of productivity score (based on completed tasks / logged hours ratios)
    # Start with base 80, add 1 point per completed task, subtract 2 per overdue task
    overdue_tasks_count = sum(1 for t in all_workspace_tasks if t.status != "COMPLETED" and t.due_date and t.due_date < now)
    productivity_score = min(100, max(50, 80 + completed_tasks_count - (overdue_tasks_count * 2)))

    # Calculation of workspace health score (averaged project health scores)
    project_health_scores = []
    all_projects = db.query(models.Project).filter(models.Project.workspace_id == workspace_id).all()
    for p in all_projects:
        p_total = len(p.tasks)
        p_overdue = sum(1 for t in p.tasks if t.status != "COMPLETED" and t.due_date and t.due_date < now)
        p_issues = db.query(models.Issue).filter(models.Issue.project_id == p.id, models.Issue.status == "OPEN").count()
        
        p_health = 100 - (p_overdue * 8) - (p_issues * 10)
        p_health = min(100, max(20, p_health))
        project_health_scores.append(p_health)
        
    workspace_health = round(sum(project_health_scores) / len(project_health_scores) if project_health_scores else 100, 1)

    # Recent activities log (limit to 6)
    activities = db.query(models.ActivityLog).filter(
        models.ActivityLog.workspace_id == workspace_id
    ).order_by(models.ActivityLog.created_at.desc()).limit(6).all()

    activity_feed = []
    for a in activities:
        activity_feed.append({
            "id": a.id,
            "description": a.description,
            "action_type": a.action_type,
            "user_name": a.user.name,
            "created_at": a.created_at.strftime("%Y-%m-%d %H:%M")
        })

    return {
        "success": True,
        "data": {
            "active_projects": active_projects_count,
            "pending_tasks": pending_tasks_count,
            "completed_rate": completion_rate,
            "active_sprints": active_sprints_count,
            "productivity_score": productivity_score,
            "project_health": workspace_health,
            "upcoming_deadlines": deadlines,
            "recent_activity": activity_feed
        }
    }


# --- CHAT / MESSAGING ENDPOINTS ---

@router.get("/workspace/{workspace_id}/chat")
async def get_chat_messages(
    workspace_id: str,
    channel_name: Optional[str] = None,
    recipient_id: Optional[str] = None,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    auth.check_workspace_member(workspace_id, user, db)

    query = db.query(models.Message).filter(models.Message.workspace_id == workspace_id)

    if channel_name:
        # Fetch channel messages
        query = query.filter(models.Message.channel_name == channel_name)
    elif recipient_id:
        # Fetch DMs between current user and recipient
        query = query.filter(
            ((models.Message.sender_id == user.id) & (models.Message.recipient_id == recipient_id)) |
            ((models.Message.sender_id == recipient_id) & (models.Message.recipient_id == user.id))
        )
    else:
        # Return all channel messages (default: general)
        query = query.filter(models.Message.channel_name == "general")

    messages = query.order_by(models.Message.created_at.asc()).all()

    result = []
    for m in messages:
        result.append({
            "id": m.id,
            "content": m.content,
            "channel_name": m.channel_name,
            "sender_id": m.sender_id,
            "sender_name": m.sender.name,
            "sender_avatar": m.sender.avatar_url,
            "created_at": m.created_at.strftime("%H:%M")
        })
    return {"success": True, "data": result}

@router.post("/workspace/{workspace_id}/chat", status_code=status.HTTP_201_CREATED)
async def send_chat_message(
    workspace_id: str,
    payload: schemas.MessageCreate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    auth.check_workspace_member(workspace_id, user, db)

    message = models.Message(
        content=payload.content,
        channel_name=payload.channel_name,
        recipient_id=payload.recipient_id,
        sender_id=user.id,
        workspace_id=workspace_id
    )
    db.add(message)
    db.commit()
    db.refresh(message)

    return {"success": True, "data": {"id": message.id}}


# --- NOTIFICATIONS ENDPOINTS ---

@router.get("/notifications")
async def get_notifications(
    workspace_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    auth.check_workspace_member(workspace_id, user, db)

    notifications = db.query(models.Notification).filter(
        models.Notification.user_id == user.id,
        models.Notification.workspace_id == workspace_id
    ).order_by(models.Notification.created_at.desc()).all()

    result = []
    for n in notifications:
        result.append({
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "type": n.type,
            "read": n.read,
            "created_at": n.created_at.strftime("%Y-%m-%d %H:%M")
        })
    return {"success": True, "data": result}

@router.patch("/notifications/{notification_id}")
async def mark_notification_read(
    notification_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    notification = db.query(models.Notification).filter(
        models.Notification.id == notification_id,
        models.Notification.user_id == user.id
    ).first()

    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    notification.read = True
    db.commit()
    return {"success": True, "message": "Notification marked as read"}

@router.patch("/notifications/mark-all-read")
async def mark_all_notifications_read(
    workspace_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    db.query(models.Notification).filter(
        models.Notification.user_id == user.id,
        models.Notification.workspace_id == workspace_id,
        models.Notification.read == False
    ).update({models.Notification.read: True}, synchronize_session=False)
    
    db.commit()
    return {"success": True, "message": "All notifications marked as read"}


# --- AI ACTION ENDPOINTS ---

@router.post("/ai/prioritize/{task_id}")
async def ai_prioritize_task(
    task_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    auth.check_workspace_member(task.project.workspace_id, user, db)

    # Call AI Priortizer logic (heurisitc or GPT)
    result = await ai.get_ai_task_prioritization(task_id, db)
    return {"success": True, "data": result}

@router.post("/ai/risk/{project_id}")
async def ai_project_risk(
    project_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    auth.check_workspace_member(project.workspace_id, user, db)

    # Call AI Risk logic
    result = await ai.get_ai_project_risk(project_id, db)
    return {"success": True, "data": result}

@router.post("/ai/copilot")
async def ai_copilot_assistant(
    payload: schemas.AICopilotAsk,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    # Find user's active workspace ID to bind context
    membership = db.query(models.WorkspaceMember).filter(models.WorkspaceMember.user_id == user.id).first()
    if not membership:
        raise HTTPException(status_code=400, detail="User is not active in any workspace")
        
    answer = await ai.ask_ai_assistant(payload.question, user.name, payload.project_id, db)
    return {"success": True, "data": {"reply": answer}}


# --- ADMIN AUDIT LOGS ---

@router.get("/workspace/{workspace_id}/audit-logs")
async def get_audit_logs(
    workspace_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    # Only Owner or Admin can review audit logs!
    auth.require_workspace_roles(workspace_id, ["OWNER", "ADMIN"], user, db)

    logs = db.query(models.ActivityLog).filter(
        models.ActivityLog.workspace_id == workspace_id
    ).order_by(models.ActivityLog.created_at.desc()).limit(100).all()

    result = []
    for l in logs:
        result.append({
            "id": l.id,
            "description": l.description,
            "action_type": l.action_type,
            "user_name": l.user.name,
            "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S")
        })
    return {"success": True, "data": result}
