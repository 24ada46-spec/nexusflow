from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend import models, schemas, auth
from datetime import datetime

router = APIRouter(tags=["Projects, Sprints & Wikis"])

# --- PROJECTS CRUD ---

@router.get("/projects")
async def get_projects(
    workspace_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    # Check workspace membership
    auth.check_workspace_member(workspace_id, user, db)

    projects = db.query(models.Project).filter(
        models.Project.workspace_id == workspace_id
    ).all()

    result = []
    for p in projects:
        # Calculate task completion rate
        total_tasks = len(p.tasks)
        completed = sum(1 for t in p.tasks if t.status == "COMPLETED")
        pct = (completed / total_tasks * 100) if total_tasks > 0 else 0

        # Calculate open issues
        issues = db.query(models.Issue).filter(
            models.Issue.project_id == p.id,
            models.Issue.status == "OPEN"
        ).count()

        # Find active sprint
        active_sprint = db.query(models.Sprint).filter(
            models.Sprint.project_id == p.id,
            models.Sprint.status == "ACTIVE"
        ).first()

        result.append({
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "status": p.status,
            "priority": p.priority,
            "deadline": p.deadline.strftime("%Y-%m-%d") if p.deadline else None,
            "task_count": total_tasks,
            "completed_count": completed,
            "completion_percentage": round(pct, 1),
            "issues_count": issues,
            "active_sprint": active_sprint.name if active_sprint else None,
            "member_count": len(p.members)
        })
    return {"success": True, "data": result}

@router.post("/projects", status_code=status.HTTP_201_CREATED)
async def create_project(
    workspace_id: str,
    payload: schemas.ProjectCreate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    # Require at least Project Manager role (OWNER, ADMIN, MANAGER/PM)
    auth.require_workspace_roles(workspace_id, ["OWNER", "ADMIN", "MANAGER"], user, db)

    project = models.Project(
        name=payload.name,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        deadline=payload.deadline,
        workspace_id=workspace_id
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    # Automatically add creator as MANAGER member of the project
    pm = models.ProjectMember(
        project_id=project.id,
        user_id=user.id,
        role="MANAGER"
    )
    db.add(pm)
    db.commit()

    # Log action
    log = models.ActivityLog(
        description=f"{user.name} created project '{project.name}'",
        action_type="CREATE",
        user_id=user.id,
        workspace_id=workspace_id,
        project_id=project.id
    )
    db.add(log)
    db.commit()

    return {"success": True, "data": {"id": project.id, "name": project.name}}

@router.get("/projects/{project_id}")
async def get_project_details(
    project_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Auth check
    auth.check_workspace_member(project.workspace_id, user, db)

    # Get members list
    members = []
    for m in project.members:
        members.append({
            "user_id": m.user.id,
            "name": m.user.name,
            "email": m.user.email,
            "avatar_url": m.user.avatar_url,
            "role": m.role
        })

    # Active sprint
    active_sprint = db.query(models.Sprint).filter(
        models.Sprint.project_id == project_id,
        models.Sprint.status == "ACTIVE"
    ).first()

    return {
        "success": True,
        "data": {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "status": project.status,
            "priority": project.priority,
            "deadline": project.deadline.strftime("%Y-%m-%d") if project.deadline else None,
            "workspace_id": project.workspace_id,
            "members": members,
            "active_sprint_id": active_sprint.id if active_sprint else None,
            "active_sprint_name": active_sprint.name if active_sprint else None
        }
    }

@router.patch("/projects/{project_id}")
async def update_project(
    project_id: str,
    payload: schemas.ProjectUpdate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    auth.require_workspace_roles(project.workspace_id, ["OWNER", "ADMIN", "MANAGER"], user, db)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    
    db.commit()

    # Log action
    log = models.ActivityLog(
        description=f"{user.name} updated project settings for '{project.name}'",
        action_type="UPDATE",
        user_id=user.id,
        workspace_id=project.workspace_id,
        project_id=project.id
    )
    db.add(log)
    db.commit()

    return {"success": True, "message": "Project updated successfully"}

@router.delete("/projects/{project_id}")
async def delete_project(
    project_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # ONLY Owner or Admin can delete projects
    auth.require_workspace_roles(project.workspace_id, ["OWNER", "ADMIN"], user, db)

    workspace_id = project.workspace_id
    project_name = project.name

    db.delete(project)
    db.commit()

    # Log action
    log = models.ActivityLog(
        description=f"{user.name} deleted project '{project_name}'",
        action_type="DELETE",
        user_id=user.id,
        workspace_id=workspace_id
    )
    db.add(log)
    db.commit()

    return {"success": True, "message": "Project deleted successfully"}


# --- SPRINTS ENDPOINTS ---

@router.get("/projects/{project_id}/sprints")
async def get_project_sprints(
    project_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    auth.check_workspace_member(project.workspace_id, user, db)

    sprints = db.query(models.Sprint).filter(
        models.Sprint.project_id == project_id
    ).all()

    result = []
    for s in sprints:
        # Sum story points
        total_pts = sum(t.story_points for t in s.tasks)
        completed_pts = sum(t.story_points for t in s.tasks if t.status == "COMPLETED")
        
        result.append({
            "id": s.id,
            "name": s.name,
            "goal": s.goal,
            "capacity": s.capacity,
            "status": s.status,
            "start_date": s.start_date.strftime("%Y-%m-%d") if s.start_date else None,
            "end_date": s.end_date.strftime("%Y-%m-%d") if s.end_date else None,
            "total_points": total_pts,
            "completed_points": completed_pts,
            "task_count": len(s.tasks)
        })
    return {"success": True, "data": result}

@router.post("/projects/{project_id}/sprints", status_code=status.HTTP_201_CREATED)
async def create_sprint(
    project_id: str,
    payload: schemas.SprintCreate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    auth.require_workspace_roles(project.workspace_id, ["OWNER", "ADMIN", "MANAGER"], user, db)

    sprint = models.Sprint(
        name=payload.name,
        goal=payload.goal,
        capacity=payload.capacity,
        start_date=payload.start_date,
        end_date=payload.end_date,
        status="PLANNED",
        project_id=project_id
    )
    db.add(sprint)
    db.commit()
    db.refresh(sprint)

    return {"success": True, "data": {"id": sprint.id, "name": sprint.name}}

@router.patch("/sprints/{sprint_id}")
async def update_sprint(
    sprint_id: str,
    payload: schemas.SprintUpdate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    sprint = db.query(models.Sprint).filter(models.Sprint.id == sprint_id).first()
    if not sprint:
        raise HTTPException(status_code=404, detail="Sprint not found")

    auth.require_workspace_roles(sprint.project.workspace_id, ["OWNER", "ADMIN", "MANAGER"], user, db)

    old_status = sprint.status
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(sprint, field, value)

    # Handle SPRINT LIFECYCLE transitions
    # If starting sprint, make sure no other sprint is ACTIVE in the project
    if old_status != "ACTIVE" and payload.status == "ACTIVE":
        active = db.query(models.Sprint).filter(
            models.Sprint.project_id == sprint.project_id,
            models.Sprint.status == "ACTIVE",
            models.Sprint.id != sprint_id
        ).first()
        if active:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot start sprint. Sprint '{active.name}' is currently ACTIVE."
            )

    # If completing sprint, move incomplete tasks back to backlog (unassigned sprint)
    if old_status == "ACTIVE" and payload.status == "COMPLETED":
        incomplete_tasks = db.query(models.Task).filter(
            models.Task.sprint_id == sprint_id,
            models.Task.status != "COMPLETED"
        ).all()
        for task in incomplete_tasks:
            task.sprint_id = None # Move back to backlog
        
    db.commit()
    return {"success": True, "message": "Sprint updated successfully"}


# --- WIKI PAGES ENDPOINTS ---

@router.get("/projects/{project_id}/wiki")
async def get_project_wiki(
    project_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    auth.check_workspace_member(project.workspace_id, user, db)

    pages = db.query(models.WikiPage).filter(
        models.WikiPage.project_id == project_id
    ).all()

    result = []
    for p in pages:
        result.append({
            "id": p.id,
            "title": p.title,
            "content": p.content,
            "parent_id": p.parent_id,
            "user_name": p.user.name,
            "updated_at": p.updated_at.strftime("%Y-%m-%d %H:%M")
        })
    return {"success": True, "data": result}

@router.post("/projects/{project_id}/wiki", status_code=status.HTTP_201_CREATED)
async def create_wiki_page(
    project_id: str,
    payload: schemas.WikiPageCreate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Team Members can create documentation wiki pages
    auth.require_workspace_roles(project.workspace_id, ["OWNER", "ADMIN", "MANAGER", "MEMBER"], user, db)

    page = models.WikiPage(
        title=payload.title,
        content=payload.content,
        parent_id=payload.parent_id,
        project_id=project_id,
        user_id=user.id
    )
    db.add(page)
    db.commit()
    db.refresh(page)

    return {"success": True, "data": {"id": page.id, "title": page.title}}

@router.patch("/wiki/{page_id}")
async def update_wiki_page(
    page_id: str,
    payload: schemas.WikiPageUpdate,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    page = db.query(models.WikiPage).filter(models.WikiPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Wiki Page not found")

    auth.require_workspace_roles(page.project.workspace_id, ["OWNER", "ADMIN", "MANAGER", "MEMBER"], user, db)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(page, field, value)
    
    db.commit()
    return {"success": True, "message": "Wiki page updated successfully"}

@router.delete("/wiki/{page_id}")
async def delete_wiki_page(
    page_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    page = db.query(models.WikiPage).filter(models.WikiPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Wiki page not found")

    auth.require_workspace_roles(page.project.workspace_id, ["OWNER", "ADMIN", "MANAGER", "MEMBER"], user, db)

    db.delete(page)
    db.commit()
    return {"success": True, "message": "Wiki page deleted successfully"}


# --- PROJECT ANALYTICS ---

@router.get("/projects/{project_id}/analytics")
async def get_project_analytics(
    project_id: str,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    auth.check_workspace_member(project.workspace_id, user, db)

    tasks = project.tasks
    total_tasks = len(tasks)
    
    # Task counts by status
    status_counts = {
        "BACKLOG": 0, "TODO": 0, "IN_PROGRESS": 0, 
        "CODE_REVIEW": 0, "TESTING": 0, "COMPLETED": 0
    }
    priority_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "URGENT": 0}
    total_story_points = 0
    completed_story_points = 0
    total_logged_minutes = 0

    for t in tasks:
        status_counts[t.status] = status_counts.get(t.status, 0) + 1
        priority_counts[t.priority] = priority_counts.get(t.priority, 0) + 1
        total_story_points += t.story_points
        if t.status == "COMPLETED":
            completed_story_points += t.story_points
        # Time Logs sum
        total_logged_minutes += sum(log.duration_minutes for log in t.time_logs)

    # Workload distribution (active tasks per team member)
    workload = {}
    for member in project.members:
        open_tasks = db.query(models.Task).filter(
            models.Task.project_id == project_id,
            models.Task.assignee_id == member.user.id,
            models.Task.status != "COMPLETED"
        ).count()
        workload[member.user.name] = open_tasks

    # Mock Sprint velocity data for Chart.js
    completed_sprints = db.query(models.Sprint).filter(
        models.Sprint.project_id == project_id,
        models.Sprint.status == "COMPLETED"
    ).all()
    
    velocity_data = []
    for s in completed_sprints:
        points = sum(t.story_points for t in s.tasks if t.status == "COMPLETED")
        velocity_data.append({"sprint_name": s.name, "velocity": points})

    return {
        "success": True,
        "data": {
            "total_tasks": total_tasks,
            "status_distribution": status_counts,
            "priority_distribution": priority_counts,
            "total_story_points": total_story_points,
            "completed_story_points": completed_story_points,
            "total_hours_logged": round(total_logged_minutes / 60, 1),
            "workload_distribution": workload,
            "velocity_data": velocity_data
        }
    }
