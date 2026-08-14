from datetime import datetime, timedelta
import random
from sqlalchemy.orm import Session
from backend.database import SessionLocal, engine, Base
from backend.auth import get_password_hash
from backend import models

def seed_db():
    print("Clearing tables...")
    # Re-create database tables
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        print("Seeding users...")
        password_hash = get_password_hash("password123")

        owner = models.User(
            email="owner@nexusflow.demo",
            password_hash=password_hash,
            name="Jane Doe (Owner)",
            avatar_url="https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=150",
            department="Management",
            status="ACTIVE"
        )
        manager = models.User(
            email="manager@nexusflow.demo",
            password_hash=password_hash,
            name="Bob Smith (Manager)",
            avatar_url="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150",
            department="Product Management",
            status="ACTIVE"
        )
        member = models.User(
            email="member@nexusflow.demo",
            password_hash=password_hash,
            name="Alice Cooper (Developer)",
            avatar_url="https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150",
            department="Engineering",
            status="ACTIVE"
        )
        client = models.User(
            email="client@nexusflow.demo",
            password_hash=password_hash,
            name="John Client (Partner)",
            avatar_url="https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150",
            department="External Partner",
            status="ACTIVE"
        )
        admin = models.User(
            email="admin@nexusflow.demo",
            password_hash=password_hash,
            name="Operations Admin",
            avatar_url="https://images.unsplash.com/photo-1519345182560-3f2917c472ef?w=150",
            department="IT Operations",
            status="ACTIVE"
        )

        db.add_all([owner, manager, member, client, admin])
        db.commit()

        # Refresh to get IDs
        db.refresh(owner)
        db.refresh(manager)
        db.refresh(member)
        db.refresh(client)
        db.refresh(admin)

        print("Seeding organizations & workspaces...")
        org = models.Organization(
            name="Nexus Corp",
            logo_url="https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=150"
        )
        db.add(org)
        db.commit()
        db.refresh(org)

        workspace = models.Workspace(
            name="Nexus Technologies",
            invite_code="nexus-tech-123",
            organization_id=org.id,
            logo_url="https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=150"
        )
        db.add(workspace)
        db.commit()
        db.refresh(workspace)

        # Add memberships
        owner_member = models.WorkspaceMember(workspace_id=workspace.id, user_id=owner.id, role="OWNER", department="Management")
        admin_member = models.WorkspaceMember(workspace_id=workspace.id, user_id=admin.id, role="ADMIN", department="Operations")
        manager_member = models.WorkspaceMember(workspace_id=workspace.id, user_id=manager.id, role="MANAGER", department="Product")
        dev_member = models.WorkspaceMember(workspace_id=workspace.id, user_id=member.id, role="MEMBER", department="Engineering")
        client_member = models.WorkspaceMember(workspace_id=workspace.id, user_id=client.id, role="CLIENT", department="External")
        
        db.add_all([owner_member, admin_member, manager_member, dev_member, client_member])
        db.commit()

        print("Seeding projects...")
        project1 = models.Project(
            name="AI DevMate",
            description="An AI-native developer companion integrated with task lifecycles, project risk intelligence, and prioritization engine.",
            status="ACTIVE",
            priority="HIGH",
            workspace_id=workspace.id,
            deadline=datetime.utcnow() + timedelta(days=30)
        )
        project2 = models.Project(
            name="RouteIQ",
            description="Logistics routing optimizer engine with real-time GPS telemetry and fuel efficiency predictive analysis.",
            status="PLANNING",
            priority="MEDIUM",
            workspace_id=workspace.id,
            deadline=datetime.utcnow() + timedelta(days=60)
        )
        project3 = models.Project(
            name="Smart City Platform",
            description="IoT sensor dashboard tracking municipal water grids, traffic lights, and energy distribution nodes.",
            status="PLANNING",
            priority="LOW",
            workspace_id=workspace.id,
            deadline=datetime.utcnow() + timedelta(days=90)
        )

        db.add_all([project1, project2, project3])
        db.commit()
        db.refresh(project1)
        db.refresh(project2)
        db.refresh(project3)

        # Project Member links
        pm1 = models.ProjectMember(project_id=project1.id, user_id=owner.id, role="MANAGER")
        pm2 = models.ProjectMember(project_id=project1.id, user_id=manager.id, role="MANAGER")
        pm3 = models.ProjectMember(project_id=project1.id, user_id=member.id, role="MEMBER")
        pm4 = models.ProjectMember(project_id=project1.id, user_id=client.id, role="GUEST")
        pm5 = models.ProjectMember(project_id=project2.id, user_id=manager.id, role="MANAGER")
        pm6 = models.ProjectMember(project_id=project2.id, user_id=member.id, role="MEMBER")

        db.add_all([pm1, pm2, pm3, pm4, pm5, pm6])
        db.commit()

        print("Seeding sprints...")
        sprint1 = models.Sprint(
            name="Sprint 1: Core AI Setup",
            goal="Integrate basic OpenAI API routes, write core prompts, and setup JSON response structures.",
            capacity=20,
            start_date=datetime.utcnow() - timedelta(days=14),
            end_date=datetime.utcnow() - timedelta(days=1),
            status="COMPLETED",
            project_id=project1.id
        )
        sprint2 = models.Sprint(
            name="Sprint 2: UI & Core Workflow",
            goal="Build interactive Kanban dashboard, sprint burndown visualizer, and live AI assistant panel.",
            capacity=25,
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            status="ACTIVE",
            project_id=project1.id
        )
        sprint3 = models.Sprint(
            name="Sprint 3: Collaboration & Files",
            goal="Add Slack-style chat channels, Notion-style wikis, and Cloudinary secure attachments.",
            capacity=30,
            start_date=datetime.utcnow() + timedelta(days=15),
            end_date=datetime.utcnow() + timedelta(days=29),
            status="PLANNED",
            project_id=project1.id
        )

        db.add_all([sprint1, sprint2, sprint3])
        db.commit()
        db.refresh(sprint1)
        db.refresh(sprint2)
        db.refresh(sprint3)

        print("Seeding labels...")
        bug_label = models.Label(name="Bug", color="#EF4444", workspace_id=workspace.id)
        feat_label = models.Label(name="Feature", color="#10B981", workspace_id=workspace.id)
        ai_label = models.Label(name="AI/ML", color="#8B5CF6", workspace_id=workspace.id)
        docs_label = models.Label(name="Docs", color="#3B82F6", workspace_id=workspace.id)

        db.add_all([bug_label, feat_label, ai_label, docs_label])
        db.commit()
        db.refresh(bug_label)
        db.refresh(feat_label)
        db.refresh(ai_label)
        db.refresh(docs_label)

        print("Seeding tasks...")
        tasks_data = [
            # Sprint 1 tasks (Completed)
            {"title": "Initialize Next.js and Prisma config", "desc": "Setup basic workspace connection", "sp": 2, "pr": "HIGH", "status": "COMPLETED", "pid": project1.id, "sid": sprint1.id, "aid": member.id, "due": datetime.utcnow() - timedelta(days=10)},
            {"title": "Setup database local models", "desc": "Define relational entities", "sp": 3, "pr": "HIGH", "status": "COMPLETED", "pid": project1.id, "sid": sprint1.id, "aid": member.id, "due": datetime.utcnow() - timedelta(days=8)},
            {"title": "Implement JWT endpoints", "desc": "Secure cookies and login paths", "sp": 5, "pr": "URGENT", "status": "COMPLETED", "pid": project1.id, "sid": sprint1.id, "aid": member.id, "due": datetime.utcnow() - timedelta(days=5)},
            {"title": "Connect OpenAI API pipeline", "desc": "Establish AI prioritizer rules", "sp": 3, "pr": "MEDIUM", "status": "COMPLETED", "pid": project1.id, "sid": sprint1.id, "aid": member.id, "due": datetime.utcnow() - timedelta(days=2)},
            
            # Sprint 2 tasks (Active Sprint)
            {"title": "Design Workspace Global Shell", "desc": "Develop sidebar and headers with themes", "sp": 3, "pr": "MEDIUM", "status": "COMPLETED", "pid": project1.id, "sid": sprint2.id, "aid": member.id, "due": datetime.utcnow() - timedelta(days=1)},
            {"title": "Build main Overview stats cards", "desc": "Display project health, velocity widgets", "sp": 3, "pr": "HIGH", "status": "IN_PROGRESS", "pid": project1.id, "sid": sprint2.id, "aid": member.id, "due": datetime.utcnow() + timedelta(days=3)},
            {"title": "Develop Kanban drag-and-drop board", "desc": "Column grid drag layout with updates", "sp": 5, "pr": "HIGH", "status": "IN_PROGRESS", "pid": project1.id, "sid": sprint2.id, "aid": member.id, "due": datetime.utcnow() + timedelta(days=4)},
            {"title": "Implement Sprint Burndown stats", "desc": "Chart.js burndown timeline calculations", "sp": 3, "pr": "MEDIUM", "status": "CODE_REVIEW", "pid": project1.id, "sid": sprint2.id, "aid": member.id, "due": datetime.utcnow() + timedelta(days=2)},
            {"title": "Create AI task prioritizer endpoint", "desc": "POST /api/ai/prioritize calculator", "sp": 3, "pr": "HIGH", "status": "TESTING", "pid": project1.id, "sid": sprint2.id, "aid": member.id, "due": datetime.utcnow() + timedelta(days=1)},
            {"title": "Create AI risk prediction engine", "desc": "POST /api/ai/risk analytics model", "sp": 5, "pr": "URGENT", "status": "TODO", "pid": project1.id, "sid": sprint2.id, "aid": member.id, "due": datetime.utcnow() + timedelta(days=1)}, # DUE TOMORROW
            {"title": "Connect AI Copilot Chat panel UI", "desc": "Enable AI questions chatbot", "sp": 5, "pr": "MEDIUM", "status": "TODO", "pid": project1.id, "sid": sprint2.id, "aid": manager.id, "due": datetime.utcnow() + timedelta(days=6)},
            {"title": "Fix auth cookie validation delay", "desc": "Investigate cookie lag in dashboard load", "sp": 1, "pr": "URGENT", "status": "IN_PROGRESS", "pid": project1.id, "sid": sprint2.id, "aid": member.id, "due": datetime.utcnow() - timedelta(days=2)}, # OVERDUE!
            
            # Backlog/Planned Tasks
            {"title": "Create Rich Text Wiki editor", "desc": "Notion-style documentation hierarchy", "sp": 8, "pr": "MEDIUM", "status": "TODO", "pid": project1.id, "sid": sprint3.id, "aid": None, "due": datetime.utcnow() + timedelta(days=20)},
            {"title": "Slack-style chat channels stubs", "desc": "Create general and development chat channels", "sp": 5, "pr": "LOW", "status": "TODO", "pid": project1.id, "sid": sprint3.id, "aid": None, "due": datetime.utcnow() + timedelta(days=25)},
            {"title": "Add file attachment pipeline", "desc": "Support tasks files uploads", "sp": 3, "pr": "LOW", "status": "BACKLOG", "pid": project1.id, "sid": None, "aid": None, "due": None},
            {"title": "Establish admin audit logs stream", "desc": "List user actions history", "sp": 2, "pr": "LOW", "status": "BACKLOG", "pid": project1.id, "sid": None, "aid": None, "due": None},
            
            # RouteIQ Tasks (Project 2)
            {"title": "Draft RouteIQ architecture specs", "desc": "Outline logistics map grid", "sp": 3, "pr": "HIGH", "status": "COMPLETED", "pid": project2.id, "sid": None, "aid": manager.id, "due": datetime.utcnow() - timedelta(days=4)},
            {"title": "Define map GPS telemetry endpoints", "desc": "Payload shapes for tracking trucks", "sp": 5, "pr": "HIGH", "status": "TODO", "pid": project2.id, "sid": None, "aid": member.id, "due": datetime.utcnow() + timedelta(days=15)},
            {"title": "Conduct fuel utilization research", "desc": "Benchmark models for fuel constants", "sp": 8, "pr": "MEDIUM", "status": "TODO", "pid": project2.id, "sid": None, "aid": member.id, "due": datetime.utcnow() + timedelta(days=30)},
            
            # Smart City Tasks (Project 3)
            {"title": "Collect water grid sensor specs", "desc": "Specs from valve pressure devices", "sp": 2, "pr": "LOW", "status": "TODO", "pid": project3.id, "sid": None, "aid": None, "due": datetime.utcnow() + timedelta(days=45)},
            {"title": "Model municipal energy distributions", "desc": "Energy connections grids mapping", "sp": 8, "pr": "LOW", "status": "BACKLOG", "pid": project3.id, "sid": None, "aid": None, "due": None},
            {"title": "Prepare platform budget allocations", "desc": "Financing dashboard review", "sp": 2, "pr": "LOW", "status": "COMPLETED", "pid": project3.id, "sid": None, "aid": owner.id, "due": datetime.utcnow() - timedelta(days=10)},
        ]

        tasks = []
        for t in tasks_data:
            task = models.Task(
                title=t["title"],
                description=t["desc"],
                story_points=t["sp"],
                priority=t["pr"],
                status=t["status"],
                project_id=t["pid"],
                sprint_id=t["sid"],
                assignee_id=t["aid"],
                reporter_id=owner.id,
                due_date=t["due"]
            )
            db.add(task)
            db.commit()
            db.refresh(task)
            tasks.append(task)

        print("Linking task labels...")
        tl1 = models.TaskLabel(task_id=tasks[0].id, label_id=docs_label.id)
        tl2 = models.TaskLabel(task_id=tasks[1].id, label_id=docs_label.id)
        tl3 = models.TaskLabel(task_id=tasks[2].id, label_id=feat_label.id)
        tl4 = models.TaskLabel(task_id=tasks[3].id, label_id=ai_label.id)
        tl5 = models.TaskLabel(task_id=tasks[5].id, label_id=feat_label.id)
        tl6 = models.TaskLabel(task_id=tasks[6].id, label_id=feat_label.id)
        tl7 = models.TaskLabel(task_id=tasks[8].id, label_id=ai_label.id)
        tl8 = models.TaskLabel(task_id=tasks[9].id, label_id=ai_label.id)
        tl9 = models.TaskLabel(task_id=tasks[9].id, label_id=bug_label.id)
        tl10 = models.TaskLabel(task_id=tasks[11].id, label_id=bug_label.id)

        db.add_all([tl1, tl2, tl3, tl4, tl5, tl6, tl7, tl8, tl9, tl10])
        db.commit()

        print("Seeding subtasks...")
        sub1 = models.Subtask(title="Database index tables definitions", task_id=tasks[1].id, completed=True)
        sub2 = models.Subtask(title="Create SQLite relations constraints", task_id=tasks[1].id, completed=True)
        sub3 = models.Subtask(title="Add secure jose configuration key", task_id=tasks[2].id, completed=True)
        sub4 = models.Subtask(title="Hook drag sensors events in browser", task_id=tasks[6].id, completed=False)
        sub5 = models.Subtask(title="Add drag placeholders layout", task_id=tasks[6].id, completed=False)

        db.add_all([sub1, sub2, sub3, sub4, sub5])
        db.commit()

        print("Seeding comments...")
        c1 = models.Comment(content="JWT implementation is working! Verify cookies use HTTP-Only secure cookies.", task_id=tasks[2].id, user_id=owner.id)
        c2 = models.Comment(content="Confirming, the backend router registers HTTP-Only SameSite cookies correctly.", task_id=tasks[2].id, user_id=member.id)
        c3 = models.Comment(content="Need to resolve the auth cookie validation delay before code review starts.", task_id=tasks[11].id, user_id=manager.id)
        c4 = models.Comment(content="I am looking into optimizing the database indexes on users joins.", task_id=tasks[11].id, user_id=member.id)

        db.add_all([c1, c2, c3, c4])
        db.commit()

        print("Seeding time logs...")
        log1 = models.TimeLog(description="Initial database design config", duration_minutes=120, task_id=tasks[0].id, user_id=member.id)
        log2 = models.TimeLog(description="Writing tables and models script", duration_minutes=180, task_id=tasks[1].id, user_id=member.id)
        log3 = models.TimeLog(description="Implementing JWT encryption cookies", duration_minutes=300, task_id=tasks[2].id, user_id=member.id)

        db.add_all([log1, log2, log3])
        db.commit()

        print("Seeding audit activity logs...")
        act1 = models.ActivityLog(description="Alice Cooper created project 'AI DevMate'", action_type="CREATE", user_id=member.id, workspace_id=workspace.id, project_id=project1.id)
        act2 = models.ActivityLog(description="Jane Doe added Bob Smith to 'AI DevMate'", action_type="UPDATE", user_id=owner.id, workspace_id=workspace.id, project_id=project1.id)
        act3 = models.ActivityLog(description="Alice Cooper moved Task #3 to COMPLETED", action_type="MOVE", user_id=member.id, workspace_id=workspace.id, project_id=project1.id, task_id=tasks[2].id)

        db.add_all([act1, act2, act3])
        db.commit()

        print("Seeding chat messages...")
        msg1 = models.Message(content="Welcome to the team workspace! General channel is live.", channel_name="general", sender_id=owner.id, workspace_id=workspace.id)
        msg2 = models.Message(content="Outstanding! I am drafting the project wiki specs today.", channel_name="general", sender_id=manager.id, workspace_id=workspace.id)
        msg3 = models.Message(content="Connected SQLite database. Ready to test active tasks.", channel_name="development", sender_id=member.id, workspace_id=workspace.id)
        msg4 = models.Message(content="Hi Jane, could you double-check the client permissions details?", recipient_id=owner.id, sender_id=client.id, workspace_id=workspace.id)
        msg5 = models.Message(content="Sure John, I will look at that right away.", recipient_id=client.id, sender_id=owner.id, workspace_id=workspace.id)

        db.add_all([msg1, msg2, msg3, msg4, msg5])
        db.commit()

        print("Seeding wiki pages...")
        wiki_root = models.WikiPage(
            title="Project Wiki & Guidelines",
            content="# Welcome to AI DevMate Documentation\nThis wiki page holds all style standards and guidelines.",
            project_id=project1.id,
            user_id=manager.id
        )
        db.add(wiki_root)
        db.commit()
        db.refresh(wiki_root)

        wiki_child1 = models.WikiPage(
            title="Coding Guidelines",
            content="## Coding Standards\n- Keep code DRY and modular.\n- Always use strict types.\n- Secure database connections.",
            parent_id=wiki_root.id,
            project_id=project1.id,
            user_id=manager.id
        )
        wiki_child2 = models.WikiPage(
            title="Git Flow Rules",
            content="## Git Standards\n- Branch name formats: feat/, fix/, docs/.\n- Always test locally before pushing.",
            parent_id=wiki_root.id,
            project_id=project1.id,
            user_id=member.id
        )
        db.add_all([wiki_child1, wiki_child2])
        db.commit()

        print("Seeding meetings...")
        meeting1 = models.Meeting(
            title="Daily Standup - Sprint 2 Progress",
            agenda="Kanban blockers review, workload, AI prioritizer sync.",
            date=datetime.utcnow(),
            start_time="10:00 AM",
            end_time="10:30 AM",
            notes="Discussed drag actions. Alice is finalizing board controls.",
            ai_summary="Daily standup resolving layouts. Decisions: tooltips added to charts. Action items: Alice - complete Kanban dnd.",
            project_id=project1.id
        )
        db.add(meeting1)
        db.commit()

        print("Seeding issues...")
        issue1 = models.Issue(
            title="Cookie Session Delay Bottleneck",
            description="Stalls page load for 2 seconds on layout mount.",
            status="OPEN",
            priority="HIGH",
            task_id=tasks[11].id,
            project_id=project1.id,
            user_id=manager.id
        )
        db.add(issue1)
        db.commit()

        print("Seeding notifications...")
        n1 = models.Notification(title="Task Assigned", message="You have been assigned: Create AI risk prediction engine.", type="ASSIGNMENT", user_id=member.id, workspace_id=workspace.id)
        n2 = models.Notification(title="Comment Added", message="Bob Smith commented on: Develop Kanban drag-and-drop board.", type="COMMENT", user_id=member.id, workspace_id=workspace.id)
        db.add_all([n1, n2])
        db.commit()

        print("Seeding completed successfully!")
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_db()
