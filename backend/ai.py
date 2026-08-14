import os
import json
from typing import Optional
from datetime import datetime
from openai import OpenAI
from sqlalchemy.orm import Session
from backend import models

# Initialize OpenAI client (if key is present)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
client = None
if OPENAI_API_KEY:
    try:
        client = OpenAI(api_key=OPENAI_API_KEY)
    except Exception as e:
        print("Failed to initialize OpenAI client:", e)

async def get_ai_task_prioritization(task_id: str, db: Session) -> dict:
    """
    POST /api/ai/prioritize
    Calculates recommended priority, reasons, urgency level, and action plans.
    """
    # Fetch task and relevant statistics
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        return {"success": False, "error": "Task not found"}

    # Gather context
    title = task.title
    desc = task.description or ""
    points = task.story_points
    priority = task.priority
    status = task.status
    due_date_str = task.due_date.strftime("%Y-%m-%d") if task.due_date else "No due date"
    
    # Calculate assignee workload (number of non-completed tasks)
    assignee_name = "Unassigned"
    workload_count = 0
    if task.assignee:
        assignee_name = task.assignee.name
        workload_count = db.query(models.Task).filter(
            models.Task.assignee_id == task.assignee_id,
            models.Task.status != "COMPLETED"
        ).count()

    # Heuristic Rule Engine (fallback or primary)
    # Analyze urgency metrics
    urgency_score = 50
    reasons = []
    suggested_action = "Maintain regular progress."

    # Factor 1: Due Date
    if task.due_date:
        days_left = (task.due_date - datetime_now()).days
        if days_left < 0:
            urgency_score += 40
            reasons.append(f"Task is overdue by {-days_left} days.")
            suggested_action = "Immediate action required. Reallocate developer hours today."
        elif days_left <= 2:
            urgency_score += 30
            reasons.append("Task is due within 48 hours.")
            suggested_action = "Prioritize above other backlog items."
        elif days_left <= 5:
            urgency_score += 15
            reasons.append("Task due date is approaching this week.")

    # Factor 2: Assignee Workload
    if workload_count > 4:
        urgency_score += 15
        reasons.append(f"Assignee ({assignee_name}) is overloaded with {workload_count} open tasks.")
        suggested_action = "Consider delegating to another developer or extending the deadline."

    # Factor 3: Story Points
    if points >= 5:
        urgency_score += 10
        reasons.append(f"Task represents a high complexity implementation ({points} story points).")

    # Factor 4: Status Blocking
    # Check if there are issues linked to this task
    issues_count = db.query(models.Issue).filter(models.Issue.task_id == task_id, models.Issue.status == "OPEN").count()
    if issues_count > 0:
        urgency_score += 20
        reasons.append(f"Task has {issues_count} open blocking issues reported.")
        suggested_action = "Resolve the linked API blockers immediately."

    # Cap score
    urgency_score = min(100, max(0, urgency_score))
    
    # Map score to priority recommendations
    rec_priority = "MEDIUM"
    if urgency_score >= 80:
        rec_priority = "URGENT"
    elif urgency_score >= 60:
        rec_priority = "HIGH"
    elif urgency_score < 35:
        rec_priority = "LOW"

    # Default result object
    ai_result = {
        "task_title": title,
        "recommended_priority": rec_priority,
        "urgency_score": urgency_score,
        "reasons": reasons if reasons else ["Task state is stable and assignee workload is optimal."],
        "suggested_action": suggested_action,
        "mode": "heuristic"
    }

    # If OpenAI is active, enhance the reasons and suggested actions using GPT!
    if client:
        try:
            prompt = f"""
            Analyze the following project task metadata and generate a professional, concise prioritization report.
            Task Title: {title}
            Description: {desc}
            Story Points: {points}
            Due Date: {due_date_str}
            Original Priority: {priority}
            Current Status: {status}
            Assignee: {assignee_name}
            Assignee Open Tasks: {workload_count}
            Blocking Issues: {issues_count}

            Return your analysis as a JSON object matching this structure:
            {{
                "recommended_priority": "LOW/MEDIUM/HIGH/URGENT",
                "reasons": ["Reason 1", "Reason 2"],
                "suggested_action": "Short actionable recommendation statement"
            }}
            """
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            data = json.loads(response.choices[0].message.content)
            ai_result.update({
                "recommended_priority": data.get("recommended_priority", rec_priority),
                "reasons": data.get("reasons", reasons),
                "suggested_action": data.get("suggested_action", suggested_action),
                "mode": "openai"
            })
        except Exception as e:
            print("OpenAI prioritize exception, using heuristics fallback:", e)

    return ai_result


async def get_ai_project_risk(project_id: str, db: Session) -> dict:
    """
    POST /api/ai/risk
    Evaluates project risk indicators: health score (0-100), risk level (LOW/MEDIUM/HIGH), factors, and recovery paths.
    """
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        return {"success": False, "error": "Project not found"}

    # Fetch tasks
    total_tasks = len(project.tasks)
    completed_tasks = sum(1 for t in project.tasks if t.status == "COMPLETED")
    overdue_tasks = 0
    blocked_tasks = 0
    unassigned_tasks = 0

    now = datetime_now()
    for t in project.tasks:
        if t.status != "COMPLETED":
            if t.due_date and t.due_date < now:
                overdue_tasks += 1
            if t.priority == "URGENT":
                blocked_tasks += 1
            if not t.assignee_id:
                unassigned_tasks += 1

    # Fetch open issues
    issues_count = db.query(models.Issue).filter(
        models.Issue.project_id == project_id,
        models.Issue.status == "OPEN"
    ).count()

    # Calculate default metrics
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 100
    
    # Calculate health score (starts at 100, drops on issues)
    health_score = 100
    risk_factors = []

    if overdue_tasks > 0:
        health_score -= (overdue_tasks * 8)
        risk_factors.append(f"{overdue_tasks} overdue tasks remaining in project.")
    if issues_count > 0:
        health_score -= (issues_count * 10)
        risk_factors.append(f"{issues_count} open blocking issues unresolved.")
    if unassigned_tasks > 0:
        health_score -= (unassigned_tasks * 4)
        risk_factors.append(f"{unassigned_tasks} tasks left without assignees.")
    if completion_rate < 40 and total_tasks > 5:
        health_score -= 15
        risk_factors.append("Overall project task completion rate is under 40%.")

    # Limit boundaries
    health_score = min(100, max(15, health_score))

    risk_level = "LOW"
    recommendations = ["Project is in excellent health. Continue current sprint schedules."]

    if health_score < 50:
        risk_level = "HIGH"
        recommendations = [
            "Reallocate team members from lower-priority tasks to resolve overdue items.",
            "Schedule an urgent sync with client to align on blockers and timeline adjustments.",
            "Assign all unassigned tasks immediately to distribute sprint loads."
        ]
    elif health_score < 80:
        risk_level = "MEDIUM"
        recommendations = [
            "Conduct a daily standup review on active items approaching deadlines.",
            "Resolve outstanding issue tickets to unblock testing states.",
            "Ensure sprint capacity limits are not exceeded in the upcoming phase."
        ]

    ai_result = {
        "project_name": project.name,
        "health_score": health_score,
        "risk_level": risk_level,
        "risk_factors": risk_factors if risk_factors else ["No severe risk factors detected."],
        "recommendations": recommendations,
        "mode": "heuristic"
    }

    if client:
        try:
            prompt = f"""
            Analyze the following project stats and return a brief project risk assessment.
            Project: {project.name}
            Total Tasks: {total_tasks}
            Completed Tasks: {completed_tasks}
            Overdue Tasks: {overdue_tasks}
            Unassigned Tasks: {unassigned_tasks}
            Open Bug Issues: {issues_count}

            Return your analysis as a JSON object matching this structure:
            {{
                "health_score": 75, // 0 to 100
                "risk_level": "LOW/MEDIUM/HIGH",
                "risk_factors": ["Factor 1", "Factor 2"],
                "recommendations": ["Recommendation 1", "Recommendation 2"]
            }}
            """
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            data = json.loads(response.choices[0].message.content)
            ai_result.update({
                "health_score": data.get("health_score", health_score),
                "risk_level": data.get("risk_level", risk_level),
                "risk_factors": data.get("risk_factors", risk_factors),
                "recommendations": data.get("recommendations", recommendations),
                "mode": "openai"
            })
        except Exception as e:
            print("OpenAI project risk exception, using heuristics fallback:", e)

    return ai_result


async def ask_ai_assistant(question: str, user_name: str, project_id: Optional[str], db: Session) -> str:
    """
    Handles chatbot prompt logic.
    Answers specific questions like "Which tasks are putting this sprint at risk?", "Who is overloaded?", etc.
    """
    question_lower = question.lower()
    
    # Heuristic chatbot parser
    if "risk" in question_lower or "sprint at risk" in question_lower:
        # Check active projects/sprints risks
        projects = db.query(models.Project).all()
        risk_summary = []
        for p in projects:
            tasks = p.tasks
            overdue = sum(1 for t in tasks if t.status != "COMPLETED" and t.due_date and t.due_date < datetime_now())
            open_issues = db.query(models.Issue).filter(models.Issue.project_id == p.id, models.Issue.status == "OPEN").count()
            if overdue > 0 or open_issues > 0:
                risk_summary.append(f"- **{p.name}**: has {overdue} overdue tasks and {open_issues} open blocking issues.")
        
        if risk_summary:
            return f"Hi {user_name}, based on current logs, the following project areas are putting your execution at risk:\n" + "\n".join(risk_summary) + "\n\n**Recommendation**: I suggest assigning the unassigned tickets and moving team members to address the overdue tasks immediately."
        else:
            return f"Hi {user_name}! Sprints are progressing smoothly. All tasks are currently on track with no overdue tasks or blocking issues detected."

    elif "overloaded" in question_lower or "capacity" in question_lower or "workload" in question_lower:
        users = db.query(models.User).all()
        overloaded_summary = []
        for u in users:
            open_tasks = db.query(models.Task).filter(models.Task.assignee_id == u.id, models.Task.status != "COMPLETED").count()
            if open_tasks > 3:
                overloaded_summary.append(f"- **{u.name}** ({u.department or 'Engineering'}): currently assigned **{open_tasks} open tasks**.")
        
        if overloaded_summary:
            return f"Here is the workload assessment, {user_name}:\n" + "\n".join(overloaded_summary) + "\n\n**Recommendation**: Redistribute upcoming tickets to developers with lighter loads to maintain velocity."
        else:
            return f"All team members have optimal workloads (under 3 active tasks each) for the current sprint, {user_name}!"

    elif "overdue" in question_lower or "late" in question_lower:
        tasks = db.query(models.Task).filter(models.Task.status != "COMPLETED").all()
        overdue_list = []
        now = datetime_now()
        for t in tasks:
            if t.due_date and t.due_date < now:
                assignee = t.assignee.name if t.assignee else "Unassigned"
                overdue_list.append(f"- **{t.title}** (Due: {t.due_date.strftime('%Y-%m-%d')}, Assignee: {assignee})")
        
        if overdue_list:
            return f"Here are the overdue tasks requiring immediate attention:\n" + "\n".join(overdue_list)
        else:
            return "Excellent news! There are currently no overdue tasks in the workspace."

    elif "prioritize" in question_lower or "what should we complete" in question_lower:
        tasks = db.query(models.Task).filter(models.Task.status != "COMPLETED").order_by(models.Task.due_date.asc()).limit(5).all()
        priority_list = []
        for t in tasks:
            priority_list.append(f"- **{t.title}** (Priority: {t.priority}, Due: {t.due_date.strftime('%Y-%m-%d') if t.due_date else 'No Date'})")
        
        if priority_list:
            return f"Based on upcoming deadlines, the team should focus on these top priorities this week:\n" + "\n".join(priority_list)
        else:
            return "Backlog is clear of immediate deadlines!"

    # OpenAI-powered Chatbot (if active)
    if client:
        try:
            # Prepare contextual data for GPT
            projects = db.query(models.Project).all()
            context_summary = []
            for p in projects:
                tasks_info = [f"Title: {t.title}, Assignee: {t.assignee.name if t.assignee else 'None'}, Status: {t.status}, Due: {t.due_date}" for t in p.tasks]
                context_summary.append(f"Project: {p.name}\nTasks:\n" + "\n".join(tasks_info))
            
            project_context = "\n\n".join(context_summary)
            
            prompt = f"""
            You are the NexusFlow AI Project Copilot. You help managers and developers track their work.
            User asking: {user_name}
            Current Date/Time: {datetime_now().strftime('%Y-%m-%d %H:%M')}
            
            Here is the project task context:
            {project_context}

            User Question: {question}

            Provide a clear, professional, markdown-formatted response answering their question based on the tasks data provided. Be concise and actionable.
            """
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300
            )
            return response.choices[0].message.content
        except Exception as e:
            print("OpenAI Chatbot exception, using heuristic reply:", e)

    # Default generic response
    return f"I am the NexusFlow AI Copilot. I can help analyze project risks, track workloads, and suggest prioritization orders. Try asking: \n- *'Which tasks are putting this sprint at risk?'* \n- *'Who is overloaded?'* \n- *'What are our top priorities?'*"

# Helper for local datetime checks
def datetime_now():
    return datetime.utcnow()
