from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend import models, schemas, auth
from datetime import datetime
from typing import Optional

router = APIRouter(tags=["Tasks, Comments & Time Logs"])

# --- TASKS CRUD ---

@router.get("/tasks")
async def get_tasks(
    project_id: str,
    sprint_id: Optional[str] = None,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    auth.check_workspace_member(project.workspace_id, user, db)

    query = db.query(models.Task).filter(models.Task.project_id == project_id)
    if sprint_id:
        if sprint_id == "backlog":
            query = query.filter(models.Task.sprint_id == None)
        else:
            query = query.filter(models.Task.sprint_id == sprint_id)

    tasks = query.all()

    result = []
    for t in tasks:
        # Resolve labels
        labels = [{
            "id": tl.label.id,
            "name": tl.label.name,
            "color": tl.label.color
        } for tl in t.task_labels]

        result.append({
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "story_points": t.story_points,
            "priority": t.priority,
            "status": t.status,
            "due_date": t.due_date.strftime("%Y-%m-%d") if t.due_date else None,
            "assignee_id": t.assignee_id,
            "assignee_name": t.assignee.name if t.assignee else "Unassigned",
            "assignee_avatar": t.assignee.avatar_url if t.assignee else None,
            "reporter_id": t.reporter_id,
            "reporter_name": t.reporter.name if t.reporter else None,
            "sprint_id": t.sprint_id,
            "sprint_name": t.sprint.name if t.sprint else None,
            "subtask_count": len(t.subtasks),
            "subtask_completed_count": sum(1 for sub in t.subtasks if sub.completed),
            "comment_count": len(t.comments),
            "labels": labels
        })
    return {"success": True, "data": result}

@router.post("/tasks", status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: schemas.TaskCreate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    auth.require_workspace_roles(project.workspace_id, ["OWNER", "ADMIN", "MANAGER", "MEMBER"], user, db)

    task = models.Task(
        title=payload.title,
        description=payload.description,
        story_points=payload.story_points,
        priority=payload.priority,
        status=payload.status,
        due_date=payload.due_date,
        assignee_id=payload.assignee_id if payload.assignee_id else None,
        reporter_id=user.id,
        project_id=payload.project_id,
        sprint_id=payload.sprint_id if payload.sprint_id else None
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # Log action
    log = models.ActivityLog(
        description=f"{user.name} created task '{task.title}'",
        action_type="CREATE",
        user_id=user.id,
        workspace_id=project.workspace_id,
        project_id=project.id,
        task_id=task.id
    )
    db.add(log)
    db.commit()

    # Generate Notification if assigned to someone else
    if task.assignee_id and task.assignee_id != user.id:
        notification = models.Notification(
            title="New Task Assigned",
            message=f"You have been assigned to: '{task.title}' by {user.name}.",
            type="ASSIGNMENT",
            user_id=task.assignee_id,
            workspace_id=project.workspace_id
        )
        db.add(notification)
        db.commit()

    return {"success": True, "data": {"id": task.id, "title": task.title}}

@router.get("/tasks/{task_id}")
async def get_task_details(
    task_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    auth.check_workspace_member(task.project.workspace_id, user, db)

    # Subtasks
    subtasks = [{
        "id": sub.id,
        "title": sub.title,
        "completed": sub.completed
    } for sub in task.subtasks]

    # Comments
    comments = [{
        "id": c.id,
        "content": c.content,
        "user_name": c.user.name,
        "user_avatar": c.user.avatar_url,
        "created_at": c.created_at.strftime("%Y-%m-%d %H:%M")
    } for c in task.comments]

    # Time logs
    time_logs = [{
        "id": log.id,
        "description": log.description,
        "duration_minutes": log.duration_minutes,
        "user_name": log.user.name,
        "date": log.date.strftime("%Y-%m-%d")
    } for log in task.time_logs]

    # Labels
    labels = [{
        "id": tl.label.id,
        "name": tl.label.name,
        "color": tl.label.color
    } for tl in task.task_labels]

    return {
        "success": True,
        "data": {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "story_points": task.story_points,
            "priority": task.priority,
            "status": task.status,
            "due_date": task.due_date.strftime("%Y-%m-%d") if task.due_date else None,
            "assignee_id": task.assignee_id,
            "assignee_name": task.assignee.name if task.assignee else "Unassigned",
            "reporter_id": task.reporter_id,
            "reporter_name": task.reporter.name if task.reporter else None,
            "project_id": task.project_id,
            "sprint_id": task.sprint_id,
            "subtasks": subtasks,
            "comments": comments,
            "time_logs": time_logs,
            "labels": labels
        }
    }

@router.patch("/tasks/{task_id}")
async def update_task(
    task_id: str,
    payload: schemas.TaskUpdate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Team member can update progress, logs, comments. Clients cannot modify tasks.
    auth.require_workspace_roles(task.project.workspace_id, ["OWNER", "ADMIN", "MANAGER", "MEMBER"], user, db)

    old_status = task.status
    old_assignee = task.assignee_id

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    
    db.commit()

    # Log action if status changed (e.g. Kanban columns move)
    if old_status != task.status:
        log = models.ActivityLog(
            description=f"{user.name} moved task '{task.title}' from {old_status} to {task.status}",
            action_type="MOVE",
            user_id=user.id,
            workspace_id=task.project.workspace_id,
            project_id=task.project_id,
            task_id=task.id
        )
        db.add(log)
        db.commit()

        # Send notification to reporter/assignee if task completed
        if task.status == "COMPLETED" and task.reporter_id and task.reporter_id != user.id:
            notification = models.Notification(
                title="Task Completed",
                message=f"Task: '{task.title}' has been completed by {user.name}.",
                type="ALERT",
                user_id=task.reporter_id,
                workspace_id=task.project.workspace_id
            )
            db.add(notification)
            db.commit()

    # Generate Notification if assignee changed
    if old_assignee != task.assignee_id and task.assignee_id and task.assignee_id != user.id:
        notification = models.Notification(
            title="Task Assigned",
            message=f"You have been assigned to: '{task.title}' by {user.name}.",
            type="ASSIGNMENT",
            user_id=task.assignee_id,
            workspace_id=task.project.workspace_id
        )
        db.add(notification)
        db.commit()

    return {"success": True, "message": "Task updated successfully"}

@router.delete("/tasks/{task_id}")
async def delete_task(
    task_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Only Owners, Admins, or PMs can delete tasks
    auth.require_workspace_roles(task.project.workspace_id, ["OWNER", "ADMIN", "MANAGER"], user, db)

    workspace_id = task.project.workspace_id
    project_id = task.project_id
    task_title = task.title

    db.delete(task)
    db.commit()

    # Log action
    log = models.ActivityLog(
        description=f"{user.name} deleted task '{task_title}'",
        action_type="DELETE",
        user_id=user.id,
        workspace_id=workspace_id,
        project_id=project_id
    )
    db.add(log)
    db.commit()

    return {"success": True, "message": "Task deleted successfully"}


# --- SUBTASKS ACTIONS ---

@router.post("/tasks/subtasks", status_code=status.HTTP_201_CREATED)
async def create_subtask(
    payload: schemas.SubtaskCreate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(models.Task.id == payload.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    auth.require_workspace_roles(task.project.workspace_id, ["OWNER", "ADMIN", "MANAGER", "MEMBER"], user, db)

    subtask = models.Subtask(
        title=payload.title,
        completed=False,
        task_id=payload.task_id
    )
    db.add(subtask)
    db.commit()
    db.refresh(subtask)

    return {"success": True, "data": {"id": subtask.id, "title": subtask.title}}

@router.patch("/tasks/subtasks/{subtask_id}")
async def toggle_subtask(
    subtask_id: str,
    payload: schemas.SubtaskToggle,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    subtask = db.query(models.Subtask).filter(models.Subtask.id == subtask_id).first()
    if not subtask:
        raise HTTPException(status_code=404, detail="Subtask not found")

    auth.require_workspace_roles(subtask.task.project.workspace_id, ["OWNER", "ADMIN", "MANAGER", "MEMBER"], user, db)

    subtask.completed = payload.completed
    db.commit()
    return {"success": True, "message": "Subtask toggled successfully"}


# --- COMMENTS ACTIONS ---

@router.post("/tasks/comments", status_code=status.HTTP_201_CREATED)
async def add_comment(
    payload: schemas.CommentCreate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(models.Task.id == payload.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Team Members AND Clients can comment on tasks!
    auth.check_workspace_member(task.project.workspace_id, user, db)

    comment = models.Comment(
        content=payload.content,
        task_id=payload.task_id,
        user_id=user.id
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)

    # Generate Notification for task assignee if someone else comments
    if task.assignee_id and task.assignee_id != user.id:
        notification = models.Notification(
            title="New Comment Added",
            message=f"{user.name} commented on task '{task.title}': \"{payload.content[:30]}...\"",
            type="COMMENT",
            user_id=task.assignee_id,
            workspace_id=task.project.workspace_id
        )
        db.add(notification)
        db.commit()

    return {"success": True, "message": "Comment added successfully"}


# --- TIME TRACKING ACTIONS ---

@router.post("/tasks/timelogs", status_code=status.HTTP_201_CREATED)
async def log_time(
    payload: schemas.TimeLogCreate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(models.Task.id == payload.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Team members can log time on tasks
    auth.require_workspace_roles(task.project.workspace_id, ["OWNER", "ADMIN", "MANAGER", "MEMBER"], user, db)

    time_log = models.TimeLog(
        description=payload.description,
        duration_minutes=payload.duration_minutes,
        task_id=payload.task_id,
        user_id=user.id
    )
    db.add(time_log)
    db.commit()

    return {"success": True, "message": f"Successfully logged {payload.duration_minutes} minutes."}
