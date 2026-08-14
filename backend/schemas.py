from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# --- AUTH SCHEMAS ---

class UserRegister(BaseModel):
    name: str = Field(..., min_length=2)
    email: EmailStr
    password: str = Field(..., min_length=6)
    inviteCode: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    avatar_url: Optional[str] = None
    department: Optional[str] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

# --- WORKSPACE SCHEMAS ---

class WorkspaceCreate(BaseModel):
    name: str = Field(..., min_length=2)

class WorkspaceMemberInvite(BaseModel):
    email: EmailStr
    role: str = "MEMBER" # OWNER, ADMIN, MANAGER, MEMBER, CLIENT
    department: Optional[str] = None

class WorkspaceMemberUpdate(BaseModel):
    role: str
    department: Optional[str] = None

# --- PROJECT SCHEMAS ---

class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2)
    description: Optional[str] = None
    status: str = "PLANNING" # PLANNING, ACTIVE, PAUSED, COMPLETED
    priority: str = "MEDIUM" # LOW, MEDIUM, HIGH, URGENT
    deadline: Optional[datetime] = None

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    deadline: Optional[datetime] = None

# --- SPRINT SCHEMAS ---

class SprintCreate(BaseModel):
    name: str = Field(..., min_length=2)
    goal: Optional[str] = None
    capacity: int = 0
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    project_id: str

class SprintUpdate(BaseModel):
    name: Optional[str] = None
    goal: Optional[str] = None
    capacity: Optional[int] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: Optional[str] = None # PLANNED, ACTIVE, COMPLETED

# --- TASK SCHEMAS ---

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=2)
    description: Optional[str] = None
    story_points: int = 0
    priority: str = "MEDIUM"
    status: str = "TODO"
    due_date: Optional[datetime] = None
    assignee_id: Optional[str] = None
    sprint_id: Optional[str] = None
    project_id: str

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    story_points: Optional[int] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    due_date: Optional[datetime] = None
    assignee_id: Optional[str] = None
    sprint_id: Optional[str] = None

class SubtaskCreate(BaseModel):
    title: str = Field(..., min_length=1)
    task_id: str

class SubtaskToggle(BaseModel):
    completed: bool

# --- COMMENT SCHEMAS ---

class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1)
    task_id: str

# --- WIKI SCHEMAS ---

class WikiPageCreate(BaseModel):
    title: str = Field(..., min_length=2)
    content: str
    parent_id: Optional[str] = None
    project_id: str

class WikiPageUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None

# --- TIMELOG SCHEMAS ---

class TimeLogCreate(BaseModel):
    description: Optional[str] = None
    duration_minutes: int = Field(..., gt=0)
    task_id: str

# --- MEETING SCHEMAS ---

class MeetingCreate(BaseModel):
    title: str = Field(..., min_length=2)
    agenda: Optional[str] = None
    date: datetime
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    notes: Optional[str] = None
    project_id: str

# --- ISSUE SCHEMAS ---

class IssueCreate(BaseModel):
    title: str = Field(..., min_length=2)
    description: Optional[str] = None
    priority: str = "MEDIUM"
    task_id: Optional[str] = None
    project_id: str

class IssueUpdate(BaseModel):
    status: str # OPEN, RESOLVED, CLOSED

# --- CHAT SCHEMAS ---

class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1)
    channel_name: Optional[str] = None # For channels
    recipient_id: Optional[str] = None # For DMs
    workspace_id: str

# --- AI ASSISTANT SCHEMAS ---

class AICopilotAsk(BaseModel):
    question: str = Field(..., min_length=2)
    project_id: Optional[str] = None
    sprint_id: Optional[str] = None
