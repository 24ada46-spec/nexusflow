import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, Table, Text
from sqlalchemy.orm import relationship
from backend.database import Base

# --- ASSOCIATION TABLES / JOIN MODELS ---

class TaskLabel(Base):
  __tablename__ = "task_labels"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  task_id = Column(String, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
  label_id = Column(String, ForeignKey("labels.id", ondelete="CASCADE"), nullable=False)

  task = relationship("Task", back_populates="task_labels")
  label = relationship("Label", back_populates="task_labels")


# --- CORE MODELS ---

class User(Base):
  __tablename__ = "users"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  email = Column(String, unique=True, index=True, nullable=False)
  password_hash = Column(String, nullable=False)
  name = Column(String, nullable=False)
  avatar_url = Column(String, nullable=True)
  department = Column(String, nullable=True)
  status = Column(String, default="ACTIVE") # ACTIVE, SUSPENDED
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  memberships = relationship("WorkspaceMember", back_populates="user", cascade="all, delete-orphan")
  project_members = relationship("ProjectMember", back_populates="user", cascade="all, delete-orphan")
  assigned_tasks = relationship("Task", foreign_keys="[Task.assignee_id]", back_populates="assignee")
  reported_tasks = relationship("Task", foreign_keys="[Task.reporter_id]", back_populates="reporter")
  comments = relationship("Comment", back_populates="user", cascade="all, delete-orphan")
  wiki_pages = relationship("WikiPage", back_populates="user", cascade="all, delete-orphan")
  time_logs = relationship("TimeLog", back_populates="user", cascade="all, delete-orphan")
  notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
  sent_messages = relationship("Message", foreign_keys="[Message.sender_id]", back_populates="sender", cascade="all, delete-orphan")
  received_messages = relationship("Message", foreign_keys="[Message.recipient_id]", back_populates="recipient")
  activity_logs = relationship("ActivityLog", back_populates="user", cascade="all, delete-orphan")
  issues = relationship("Issue", back_populates="user", cascade="all, delete-orphan")
  attachments = relationship("Attachment", back_populates="user", cascade="all, delete-orphan")


class Organization(Base):
  __tablename__ = "organizations"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  name = Column(String, nullable=False)
  logo_url = Column(String, nullable=True)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  workspaces = relationship("Workspace", back_populates="organization", cascade="all, delete-orphan")


class Workspace(Base):
  __tablename__ = "workspaces"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  name = Column(String, nullable=False)
  logo_url = Column(String, nullable=True)
  invite_code = Column(String, unique=True, index=True, nullable=False)
  organization_id = Column(String, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  organization = relationship("Organization", back_populates="workspaces")
  members = relationship("WorkspaceMember", back_populates="workspace", cascade="all, delete-orphan")
  projects = relationship("Project", back_populates="workspace", cascade="all, delete-orphan")
  notifications = relationship("Notification", back_populates="workspace", cascade="all, delete-orphan")
  messages = relationship("Message", back_populates="workspace", cascade="all, delete-orphan")
  activity_logs = relationship("ActivityLog", back_populates="workspace", cascade="all, delete-orphan")
  labels = relationship("Label", back_populates="workspace", cascade="all, delete-orphan")
  integrations = relationship("Integration", back_populates="workspace", cascade="all, delete-orphan")
  settings = relationship("Settings", back_populates="workspace", cascade="all, delete-orphan")


class WorkspaceMember(Base):
  __tablename__ = "workspace_members"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  workspace_id = Column(String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
  user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  role = Column(String, default="MEMBER") # OWNER, ADMIN, MANAGER, MEMBER, CLIENT
  department = Column(String, nullable=True)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  workspace = relationship("Workspace", back_populates="members")
  user = relationship("User", back_populates="memberships")


class Role(Base):
  __tablename__ = "roles"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  name = Column(String, unique=True, nullable=False) # OWNER, ADMIN, MANAGER, MEMBER, CLIENT
  description = Column(String, nullable=True)
  permissions = Column(Text, nullable=False) # Comma-separated values or JSON (e.g. "task:create,task:edit")


class Project(Base):
  __tablename__ = "projects"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  name = Column(String, nullable=False)
  description = Column(Text, nullable=True)
  status = Column(String, default="PLANNING") # PLANNING, ACTIVE, PAUSED, COMPLETED
  priority = Column(String, default="MEDIUM") # LOW, MEDIUM, HIGH, URGENT
  deadline = Column(DateTime, nullable=True)
  workspace_id = Column(String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  workspace = relationship("Workspace", back_populates="projects")
  members = relationship("ProjectMember", back_populates="project", cascade="all, delete-orphan")
  tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")
  sprints = relationship("Sprint", back_populates="project", cascade="all, delete-orphan")
  wiki_pages = relationship("WikiPage", back_populates="project", cascade="all, delete-orphan")
  meetings = relationship("Meeting", back_populates="project", cascade="all, delete-orphan")
  attachments = relationship("Attachment", back_populates="project")
  issues = relationship("Issue", back_populates="project", cascade="all, delete-orphan")
  activity_logs = relationship("ActivityLog", back_populates="project", cascade="all, delete-orphan")


class ProjectMember(Base):
  __tablename__ = "project_members"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  project_id = Column(String, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
  user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  role = Column(String, default="MEMBER") # MANAGER, MEMBER, GUEST
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  project = relationship("Project", back_populates="members")
  user = relationship("User", back_populates="project_members")


class Sprint(Base):
  __tablename__ = "sprints"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  name = Column(String, nullable=False)
  goal = Column(Text, nullable=True)
  capacity = Column(Integer, default=0)
  start_date = Column(DateTime, nullable=True)
  end_date = Column(DateTime, nullable=True)
  status = Column(String, default="PLANNED") # PLANNED, ACTIVE, COMPLETED
  project_id = Column(String, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  project = relationship("Project", back_populates="sprints")
  tasks = relationship("Task", back_populates="sprint")


class Task(Base):
  __tablename__ = "tasks"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  title = Column(String, nullable=False)
  description = Column(Text, nullable=True)
  story_points = Column(Integer, default=0)
  priority = Column(String, default="MEDIUM") # LOW, MEDIUM, HIGH, URGENT
  status = Column(String, default="TODO") # BACKLOG, TODO, IN_PROGRESS, CODE_REVIEW, TESTING, COMPLETED
  due_date = Column(DateTime, nullable=True)
  assignee_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
  reporter_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
  project_id = Column(String, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
  sprint_id = Column(String, ForeignKey("sprints.id", ondelete="SET NULL"), nullable=True)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  project = relationship("Project", back_populates="tasks")
  sprint = relationship("Sprint", back_populates="tasks")
  assignee = relationship("User", foreign_keys=[assignee_id], back_populates="assigned_tasks")
  reporter = relationship("User", foreign_keys=[reporter_id], back_populates="reported_tasks")
  
  subtasks = relationship("Subtask", back_populates="task", cascade="all, delete-orphan")
  comments = relationship("Comment", back_populates="task", cascade="all, delete-orphan")
  attachments = relationship("Attachment", back_populates="task", cascade="all, delete-orphan")
  time_logs = relationship("TimeLog", back_populates="task", cascade="all, delete-orphan")
  issues = relationship("Issue", back_populates="task", cascade="all, delete-orphan")
  activity_logs = relationship("ActivityLog", back_populates="task", cascade="all, delete-orphan")
  task_labels = relationship("TaskLabel", back_populates="task", cascade="all, delete-orphan")


class Subtask(Base):
  __tablename__ = "subtasks"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  title = Column(String, nullable=False)
  completed = Column(Boolean, default=False)
  task_id = Column(String, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  task = relationship("Task", back_populates="subtasks")


class Label(Base):
  __tablename__ = "labels"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  name = Column(String, nullable=False)
  color = Column(String, default="#6B7280")
  workspace_id = Column(String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)

  # Relationships
  workspace = relationship("Workspace", back_populates="labels")
  task_labels = relationship("TaskLabel", back_populates="label", cascade="all, delete-orphan")


class Comment(Base):
  __tablename__ = "comments"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  content = Column(Text, nullable=False)
  task_id = Column(String, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
  user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  task = relationship("Task", back_populates="comments")
  user = relationship("User", back_populates="comments")


class Attachment(Base):
  __tablename__ = "attachments"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  filename = Column(String, nullable=False)
  url = Column(String, nullable=False)
  mime_type = Column(String, nullable=False)
  size = Column(Integer, nullable=False)
  task_id = Column(String, ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True)
  project_id = Column(String, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
  user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)

  # Relationships
  task = relationship("Task", back_populates="attachments")
  project = relationship("Project", back_populates="attachments")
  user = relationship("User", back_populates="attachments")


class WikiPage(Base):
  __tablename__ = "wiki_pages"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  title = Column(String, nullable=False)
  content = Column(Text, nullable=False)
  parent_id = Column(String, ForeignKey("wiki_pages.id", ondelete="SET NULL"), nullable=True)
  project_id = Column(String, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
  user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  project = relationship("Project", back_populates="wiki_pages")
  user = relationship("User", back_populates="wiki_pages")
  parent = relationship("WikiPage", remote_side=[id], backref="children")


class Meeting(Base):
  __tablename__ = "meetings"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  title = Column(String, nullable=False)
  agenda = Column(Text, nullable=True)
  date = Column(DateTime, nullable=False)
  start_time = Column(String, nullable=True)
  end_time = Column(String, nullable=True)
  notes = Column(Text, nullable=True)
  ai_summary = Column(Text, nullable=True)
  project_id = Column(String, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  project = relationship("Project", back_populates="meetings")


class TimeLog(Base):
  __tablename__ = "time_logs"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  description = Column(String, nullable=True)
  duration_minutes = Column(Integer, nullable=False)
  date = Column(DateTime, default=datetime.utcnow)
  task_id = Column(String, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
  user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  task = relationship("Task", back_populates="time_logs")
  user = relationship("User", back_populates="time_logs")


class Notification(Base):
  __tablename__ = "notifications"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  title = Column(String, nullable=False)
  message = Column(Text, nullable=False)
  type = Column(String, default="INFO") # INFO, ASSIGNMENT, COMMENT, MENTION, ALERT
  read = Column(Boolean, default=False)
  user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  workspace_id = Column(String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)

  # Relationships
  user = relationship("User", back_populates="notifications")
  workspace = relationship("Workspace", back_populates="notifications")


class Message(Base):
  __tablename__ = "messages"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  content = Column(Text, nullable=False)
  channel_name = Column(String, nullable=True) # e.g. "general", "development", or null for DMs
  recipient_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True) # for DMs
  sender_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  workspace_id = Column(String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)

  # Relationships
  sender = relationship("User", foreign_keys=[sender_id], back_populates="sent_messages")
  recipient = relationship("User", foreign_keys=[recipient_id], back_populates="received_messages")
  workspace = relationship("Workspace", back_populates="messages")


class ActivityLog(Base):
  __tablename__ = "activity_logs"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  description = Column(Text, nullable=False)
  action_type = Column(String, nullable=False) # CREATE, UPDATE, DELETE, MOVE, AUTH
  user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  workspace_id = Column(String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
  project_id = Column(String, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
  task_id = Column(String, ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True)
  created_at = Column(DateTime, default=datetime.utcnow)

  # Relationships
  user = relationship("User", back_populates="activity_logs")
  workspace = relationship("Workspace", back_populates="activity_logs")
  project = relationship("Project", back_populates="activity_logs")
  task = relationship("Task", back_populates="activity_logs")


class Issue(Base):
  __tablename__ = "issues"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  title = Column(String, nullable=False)
  description = Column(Text, nullable=True)
  status = Column(String, default="OPEN") # OPEN, RESOLVED, CLOSED
  priority = Column(String, default="MEDIUM") # LOW, MEDIUM, HIGH, URGENT
  task_id = Column(String, ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True)
  project_id = Column(String, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
  user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  task = relationship("Task", back_populates="issues")
  project = relationship("Project", back_populates="issues")
  user = relationship("User", back_populates="issues")


class Integration(Base):
  __tablename__ = "integrations"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  type = Column(String, nullable=False) # GITHUB, SLACK, CALENDAR
  config = Column(Text, nullable=False) # JSON configuration string
  workspace_id = Column(String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)
  updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

  # Relationships
  workspace = relationship("Workspace", back_populates="integrations")


class Settings(Base):
  __tablename__ = "settings"
  id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
  key = Column(String, nullable=False)
  value = Column(String, nullable=False)
  workspace_id = Column(String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)

  # Relationships
  workspace = relationship("Workspace", back_populates="settings")
