import { PrismaClient } from '@prisma/client';
import * as bcrypt from 'bcryptjs';

const prisma = new PrismaClient();

async function main() {
  console.log('Seeding database...');

  // Clean existing data
  await prisma.settings.deleteMany({});
  await prisma.integration.deleteMany({});
  await prisma.issue.deleteMany({});
  await prisma.activityLog.deleteMany({});
  await prisma.message.deleteMany({});
  await prisma.notification.deleteMany({});
  await prisma.timeLog.deleteMany({});
  await prisma.meeting.deleteMany({});
  await prisma.wikiPage.deleteMany({});
  await prisma.attachment.deleteMany({});
  await prisma.comment.deleteMany({});
  await prisma.taskLabel.deleteMany({});
  await prisma.label.deleteMany({});
  await prisma.task.deleteMany({});
  await prisma.sprint.deleteMany({});
  await prisma.projectMember.deleteMany({});
  await prisma.project.deleteMany({});
  await prisma.workspaceMember.deleteMany({});
  await prisma.workspace.deleteMany({});
  await prisma.organization.deleteMany({});
  await prisma.user.deleteMany({});

  // 1. Create Users
  const passwordHash = bcrypt.hashSync('password123', 10);

  const owner = await prisma.user.create({
    data: {
      email: 'owner@nexusflow.demo',
      passwordHash,
      name: 'Jane Doe (Owner)',
      avatarUrl: 'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=150',
      department: 'Management',
      status: 'ACTIVE',
    },
  });

  const manager = await prisma.user.create({
    data: {
      email: 'manager@nexusflow.demo',
      passwordHash,
      name: 'Bob Smith (Manager)',
      avatarUrl: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150',
      department: 'Product Management',
      status: 'ACTIVE',
    },
  });

  const member = await prisma.user.create({
    data: {
      email: 'member@nexusflow.demo',
      passwordHash,
      name: 'Alice Cooper (Developer)',
      avatarUrl: 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150',
      department: 'Engineering',
      status: 'ACTIVE',
    },
  });

  const client = await prisma.user.create({
    data: {
      email: 'client@nexusflow.demo',
      passwordHash,
      name: 'John Client (Partner)',
      avatarUrl: 'https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150',
      department: 'External Partner',
      status: 'ACTIVE',
    },
  });

  const admin = await prisma.user.create({
    data: {
      email: 'admin@nexusflow.demo',
      passwordHash,
      name: 'Operations Admin',
      avatarUrl: 'https://images.unsplash.com/photo-1519345182560-3f2917c472ef?w=150',
      department: 'IT Operations',
      status: 'ACTIVE',
    },
  });

  console.log('Users created.');

  // 2. Create Organization & Workspace
  const org = await prisma.organization.create({
    data: {
      name: 'Nexus Corp',
      logoUrl: 'https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=150',
    },
  });

  const workspace = await prisma.workspace.create({
    data: {
      name: 'Nexus Technologies',
      inviteCode: 'nexus-tech-123',
      organizationId: org.id,
      logoUrl: 'https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=150',
    },
  });

  // Create Workspace Members
  await prisma.workspaceMember.createMany({
    data: [
      { workspaceId: workspace.id, userId: owner.id, role: 'OWNER', department: 'Management' },
      { workspaceId: workspace.id, userId: admin.id, role: 'ADMIN', department: 'Operations' },
      { workspaceId: workspace.id, userId: manager.id, role: 'MANAGER', department: 'Product' },
      { workspaceId: workspace.id, userId: member.id, role: 'MEMBER', department: 'Engineering' },
      { workspaceId: workspace.id, userId: client.id, role: 'CLIENT', department: 'External' },
    ],
  });

  console.log('Workspace & members created.');

  // 3. Create Projects
  const project1 = await prisma.project.create({
    data: {
      name: 'AI DevMate',
      description: 'An AI-native developer companion integrated with core task lifecycles, project risk intelligence, and prioritization engine.',
      status: 'ACTIVE',
      priority: 'HIGH',
      workspaceId: workspace.id,
      deadline: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000), // 30 days from now
    },
  });

  const project2 = await prisma.project.create({
    data: {
      name: 'RouteIQ',
      description: 'Logistics routing optimizer engine with real-time GPS telemetry and fuel efficiency predictive analysis.',
      status: 'PLANNING',
      priority: 'MEDIUM',
      workspaceId: workspace.id,
      deadline: new Date(Date.now() + 60 * 24 * 60 * 60 * 1000), // 60 days from now
    },
  });

  const project3 = await prisma.project.create({
    data: {
      name: 'Smart City Platform',
      description: 'IoT sensor dashboard tracking municipal water grids, traffic lights, and energy distribution nodes.',
      status: 'PLANNING',
      priority: 'LOW',
      workspaceId: workspace.id,
      deadline: new Date(Date.now() + 90 * 24 * 60 * 60 * 1000), // 90 days from now
    },
  });

  // Assign Project Members
  await prisma.projectMember.createMany({
    data: [
      { projectId: project1.id, userId: owner.id, role: 'MANAGER' },
      { projectId: project1.id, userId: manager.id, role: 'MANAGER' },
      { projectId: project1.id, userId: member.id, role: 'MEMBER' },
      { projectId: project1.id, userId: client.id, role: 'GUEST' },
      { projectId: project2.id, userId: manager.id, role: 'MANAGER' },
      { projectId: project2.id, userId: member.id, role: 'MEMBER' },
    ],
  });

  console.log('Projects and memberships created.');

  // 4. Create Sprints for Project 1 (AI DevMate)
  const sprint1 = await prisma.sprint.create({
    data: {
      name: 'Sprint 1: Core AI Setup',
      goal: 'Integrate basic OpenAI API routes, write core prompts, and setup JSON response structures.',
      capacity: 20,
      startDate: new Date(Date.now() - 14 * 24 * 60 * 60 * 1000),
      endDate: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000),
      status: 'COMPLETED',
      projectId: project1.id,
    },
  });

  const sprint2 = await prisma.sprint.create({
    data: {
      name: 'Sprint 2: UI & Core Workflow',
      goal: 'Build interactive Kanban dashboard, sprint burndown visualizer, and live AI assistant panel.',
      capacity: 25,
      startDate: new Date(Date.now()),
      endDate: new Date(Date.now() + 14 * 24 * 60 * 60 * 1000),
      status: 'ACTIVE',
      projectId: project1.id,
    },
  });

  const sprint3 = await prisma.sprint.create({
    data: {
      name: 'Sprint 3: Collaboration & Files',
      goal: 'Add Slack-style chat channels, Notion-style wikis, and Cloudinary secure attachments.',
      capacity: 30,
      startDate: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000),
      endDate: new Date(Date.now() + 29 * 24 * 60 * 60 * 1000),
      status: 'PLANNED',
      projectId: project1.id,
    },
  });

  console.log('Sprints created.');

  // 5. Labels
  const bugLabel = await prisma.label.create({
    data: { name: 'Bug', color: '#EF4444', workspaceId: workspace.id },
  });
  const featureLabel = await prisma.label.create({
    data: { name: 'Feature', color: '#10B981', workspaceId: workspace.id },
  });
  const aiLabel = await prisma.label.create({
    data: { name: 'AI/ML', color: '#8B5CF6', workspaceId: workspace.id },
  });
  const docsLabel = await prisma.label.create({
    data: { name: 'Docs', color: '#3B82F6', workspaceId: workspace.id },
  });

  // 6. Tasks (At least 25 Tasks across Backlog, Todo, In Progress, Code Review, Testing, Completed)
  // We distribute them between projects and sprints
  const tasksData = [
    // SPRINT 1 TASKS (COMPLETED)
    {
      title: 'Initialize Next.js and Prisma config',
      description: 'Setup the basic application workspace, database connections, and folders.',
      storyPoints: 2,
      priority: 'HIGH',
      status: 'COMPLETED',
      projectId: project1.id,
      sprintId: sprint1.id,
      assigneeId: member.id,
      reporterId: manager.id,
      dueDate: new Date(Date.now() - 10 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Setup PostgreSQL local/production models',
      description: 'Define relational entities for users, projects, tasks, sprints, and channels.',
      storyPoints: 3,
      priority: 'HIGH',
      status: 'COMPLETED',
      projectId: project1.id,
      sprintId: sprint1.id,
      assigneeId: member.id,
      reporterId: owner.id,
      dueDate: new Date(Date.now() - 8 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Implement JWT session authentication endpoints',
      description: 'Secure API paths and cookies for login, register, and token validations.',
      storyPoints: 5,
      priority: 'URGENT',
      status: 'COMPLETED',
      projectId: project1.id,
      sprintId: sprint1.id,
      assigneeId: member.id,
      reporterId: manager.id,
      dueDate: new Date(Date.now() - 5 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Connect OpenAI Node.js SDK and mock fallbacks',
      description: 'Establish prompt pipeline for task prioritizer and project risks analyzer.',
      storyPoints: 3,
      priority: 'MEDIUM',
      status: 'COMPLETED',
      projectId: project1.id,
      sprintId: sprint1.id,
      assigneeId: member.id,
      reporterId: owner.id,
      dueDate: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000),
    },

    // SPRINT 2 TASKS (ACTIVE SPRINT)
    {
      title: 'Design Workspace Sidebar and Global Shell',
      description: 'Develop the standard layouts with dark/light toggles and quick switches.',
      storyPoints: 3,
      priority: 'MEDIUM',
      status: 'COMPLETED',
      projectId: project1.id,
      sprintId: sprint2.id,
      assigneeId: member.id,
      reporterId: owner.id,
      dueDate: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Build main Overview stats cards and Recharts',
      description: 'Display project health, velocity, workload widgets on workspace entry.',
      storyPoints: 3,
      priority: 'HIGH',
      status: 'IN_PROGRESS',
      projectId: project1.id,
      sprintId: sprint2.id,
      assigneeId: member.id,
      reporterId: manager.id,
      dueDate: new Date(Date.now() + 3 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Develop Kanban drag-and-drop board',
      description: 'Build a premium column grid allowing dragging tasks through stages with updates.',
      storyPoints: 5,
      priority: 'HIGH',
      status: 'IN_PROGRESS',
      projectId: project1.id,
      sprintId: sprint2.id,
      assigneeId: member.id,
      reporterId: manager.id,
      dueDate: new Date(Date.now() + 4 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Implement Sprint Burndown & Velocity stats',
      description: 'Show story points completion metrics over elapsed sprint timelines.',
      storyPoints: 3,
      priority: 'MEDIUM',
      status: 'CODE_REVIEW',
      projectId: project1.id,
      sprintId: sprint2.id,
      assigneeId: member.id,
      reporterId: owner.id,
      dueDate: new Date(Date.now() + 2 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Create AI task prioritization backend endpoint',
      description: 'POST /api/ai/prioritize to calculate optimal task focus orders.',
      storyPoints: 3,
      priority: 'HIGH',
      status: 'TESTING',
      projectId: project1.id,
      sprintId: sprint2.id,
      assigneeId: member.id,
      reporterId: manager.id,
      dueDate: new Date(Date.now() + 1 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Create AI risk detection prediction engine',
      description: 'POST /api/ai/risk to analyze delayed deadlines and assignee bottlenecks.',
      storyPoints: 5,
      priority: 'URGENT',
      status: 'TODO',
      projectId: project1.id,
      sprintId: sprint2.id,
      assigneeId: member.id,
      reporterId: manager.id,
      dueDate: new Date(Date.now() + 1 * 24 * 60 * 60 * 1000), // VERY URGENT, DUE TOMORROW
    },
    {
      title: 'Connect AI Copilot Chat panel UI',
      description: 'Enable querying projects, overdue items, and workload logs directly in chat.',
      storyPoints: 5,
      priority: 'MEDIUM',
      status: 'TODO',
      projectId: project1.id,
      sprintId: sprint2.id,
      assigneeId: manager.id,
      reporterId: owner.id,
      dueDate: new Date(Date.now() + 6 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Fix auth session cookie validation delay',
      description: 'Investigate token refresh performance bottleneck on layout loads.',
      storyPoints: 1,
      priority: 'URGENT',
      status: 'IN_PROGRESS',
      projectId: project1.id,
      sprintId: sprint2.id,
      assigneeId: member.id,
      reporterId: admin.id,
      dueDate: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000), // OVERDUE TASK!
    },

    // FUTURE SPRINT & BACKLOG TASKS
    {
      title: 'Create Rich Text Wiki / Document editor',
      description: 'Notion-style documentation hierarchy and page creation tools.',
      storyPoints: 8,
      priority: 'MEDIUM',
      status: 'TODO',
      projectId: project1.id,
      sprintId: sprint3.id,
      assigneeId: null,
      reporterId: manager.id,
      dueDate: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Slack-style chat channels & stubs',
      description: 'Create general, development, and team-specific channels in chat tab.',
      storyPoints: 5,
      priority: 'LOW',
      status: 'TODO',
      projectId: project1.id,
      sprintId: sprint3.id,
      assigneeId: null,
      reporterId: manager.id,
      dueDate: new Date(Date.now() + 25 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Add Cloudinary attachment upload pipeline',
      description: 'Support task asset references, size validations, and secure paths.',
      storyPoints: 3,
      priority: 'LOW',
      status: 'BACKLOG',
      projectId: project1.id,
      sprintId: null,
      assigneeId: null,
      reporterId: owner.id,
      dueDate: null,
    },
    {
      title: 'Establish admin audit logging dashboard',
      description: 'List user operations history, role updates, and system activities.',
      storyPoints: 2,
      priority: 'LOW',
      status: 'BACKLOG',
      projectId: project1.id,
      sprintId: null,
      assigneeId: null,
      reporterId: admin.id,
      dueDate: null,
    },

    // ROUTEIQ TASKS (PROJECT 2)
    {
      title: 'Draft RouteIQ architecture specs document',
      description: 'Outline requirements for geographic calculations and maps API integration.',
      storyPoints: 3,
      priority: 'HIGH',
      status: 'COMPLETED',
      projectId: project2.id,
      sprintId: null,
      assigneeId: manager.id,
      reporterId: owner.id,
      dueDate: new Date(Date.now() - 4 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Define map nodes and GPS telemetry endpoints',
      description: 'Database schema extensions and payload shapes for tracking delivery trucks.',
      storyPoints: 5,
      priority: 'HIGH',
      status: 'TODO',
      projectId: project2.id,
      sprintId: null,
      assigneeId: member.id,
      reporterId: manager.id,
      dueDate: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Conduct pilot fuel utilization research',
      description: 'Benchmark standard models for truck logistics fuel coefficients.',
      storyPoints: 8,
      priority: 'MEDIUM',
      status: 'TODO',
      projectId: project2.id,
      sprintId: null,
      assigneeId: member.id,
      reporterId: owner.id,
      dueDate: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Optimize route solving algorithm heuristics',
      description: 'Integrate classic traveling salesman solution with traffic congestion weights.',
      storyPoints: 8,
      priority: 'HIGH',
      status: 'BACKLOG',
      projectId: project2.id,
      sprintId: null,
      assigneeId: null,
      reporterId: manager.id,
      dueDate: null,
    },

    // SMART CITY Platform TASKS (PROJECT 3)
    {
      title: 'Collect IoT water grid mesh spec sheets',
      description: 'Obtain sensor interface schemas from flowmeters and pressure valves.',
      storyPoints: 2,
      priority: 'LOW',
      status: 'TODO',
      projectId: project3.id,
      sprintId: null,
      assigneeId: null,
      reporterId: owner.id,
      dueDate: new Date(Date.now() + 45 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Configure traffic light timing sequence feeds',
      description: 'Establish webhooks capturing real-time color states of municipal junctions.',
      storyPoints: 5,
      priority: 'MEDIUM',
      status: 'TODO',
      projectId: project3.id,
      sprintId: null,
      assigneeId: null,
      reporterId: manager.id,
      dueDate: new Date(Date.now() + 50 * 24 * 60 * 60 * 1000),
    },
    {
      title: 'Model municipal energy distribution grids',
      description: 'Prepare visual grid connection trees mapping high-voltage substations.',
      storyPoints: 8,
      priority: 'LOW',
      status: 'BACKLOG',
      projectId: project3.id,
      sprintId: null,
      assigneeId: null,
      reporterId: owner.id,
      dueDate: null,
    },
    {
      title: 'Setup water grid sensor alert pipelines',
      description: 'Implement system thresholds and immediate SMS notifications triggers.',
      storyPoints: 3,
      priority: 'HIGH',
      status: 'BACKLOG',
      projectId: project3.id,
      sprintId: null,
      assigneeId: null,
      reporterId: manager.id,
      dueDate: null,
    },
    {
      title: 'Prepare Smart City platform budget allocation',
      description: 'Align project plans and timeline projections with financing panels.',
      storyPoints: 2,
      priority: 'LOW',
      status: 'COMPLETED',
      projectId: project3.id,
      sprintId: null,
      assigneeId: owner.id,
      reporterId: owner.id,
      dueDate: new Date(Date.now() - 10 * 24 * 60 * 60 * 1000),
    },
  ];

  const tasks: any[] = [];
  for (const t of tasksData) {
    const task = await prisma.task.create({
      data: t,
    });
    tasks.push(task);
  }

  console.log(`Created ${tasks.length} tasks.`);

  // 7. Connect labels to some tasks
  await prisma.taskLabel.createMany({
    data: [
      { taskId: tasks[0].id, labelId: docsLabel.id },
      { taskId: tasks[1].id, labelId: docsLabel.id },
      { taskId: tasks[2].id, labelId: featureLabel.id },
      { taskId: tasks[3].id, labelId: aiLabel.id },
      { taskId: tasks[3].id, labelId: featureLabel.id },
      { taskId: tasks[5].id, labelId: featureLabel.id },
      { taskId: tasks[6].id, labelId: featureLabel.id },
      { taskId: tasks[7].id, labelId: featureLabel.id },
      { taskId: tasks[8].id, labelId: aiLabel.id },
      { taskId: tasks[9].id, labelId: aiLabel.id },
      { taskId: tasks[9].id, labelId: bugLabel.id },
      { taskId: tasks[11].id, labelId: bugLabel.id },
    ],
  });

  // 8. Create Subtasks for complex tasks
  await prisma.task.createMany({
    data: [
      {
        title: 'Database constraints and migration triggers',
        parentTaskId: tasks[1].id,
        projectId: project1.id,
        status: 'COMPLETED',
        priority: 'HIGH',
      },
      {
        title: 'Document ER diagram with schema relationships',
        parentTaskId: tasks[1].id,
        projectId: project1.id,
        status: 'COMPLETED',
        priority: 'LOW',
      },
      {
        title: 'Setup cookie encryption using jose',
        parentTaskId: tasks[2].id,
        projectId: project1.id,
        status: 'COMPLETED',
        priority: 'HIGH',
      },
      {
        title: 'Test login and register validation rules',
        parentTaskId: tasks[2].id,
        projectId: project1.id,
        status: 'COMPLETED',
        priority: 'MEDIUM',
      },
      {
        title: 'Build drag items with dnd-kit sensors',
        parentTaskId: tasks[6].id,
        projectId: project1.id,
        status: 'IN_PROGRESS',
        priority: 'HIGH',
      },
      {
        title: 'Design ghost dragging drop placeholder visual',
        parentTaskId: tasks[6].id,
        projectId: project1.id,
        status: 'TODO',
        priority: 'MEDIUM',
      },
    ],
  });

  console.log('Subtasks created.');

  // 9. Comments
  await prisma.comment.createMany({
    data: [
      {
        content: 'JWT implementation is looking very solid! Please verify cookies use httpOnly and secure flags.',
        taskId: tasks[2].id,
        userId: owner.id,
        createdAt: new Date(Date.now() - 4 * 24 * 60 * 60 * 1000),
      },
      {
        content: 'Yes Jane, I configured httpOnly, SameSite=Lax, and Secure flags on JWT cookies.',
        taskId: tasks[2].id,
        userId: member.id,
        createdAt: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000),
      },
      {
        content: 'I noticed some delay in local state updates during drag actions on Kanban board. Let’s add optimistic updates!',
        taskId: tasks[6].id,
        userId: manager.id,
        createdAt: new Date(Date.now() - 12 * 60 * 60 * 1000),
      },
      {
        content: 'I am implementing the optimistic UI state updates right now, Bob.',
        taskId: tasks[6].id,
        userId: member.id,
        createdAt: new Date(Date.now() - 10 * 60 * 60 * 1000),
      },
      {
        content: 'We need to resolve this cookie validation bottleneck today. It blocks local layout checks.',
        taskId: tasks[11].id,
        userId: manager.id,
        createdAt: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000),
      },
    ],
  });

  // 10. Time Logs
  await prisma.timeLog.createMany({
    data: [
      { description: 'Initial schema design and configurations', durationMinutes: 120, taskId: tasks[0].id, userId: member.id, date: new Date(Date.now() - 9 * 24 * 60 * 60 * 1000) },
      { description: 'Writing migration tables and index setup', durationMinutes: 180, taskId: tasks[1].id, userId: member.id, date: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000) },
      { description: 'Coding cookie sessions and verify route paths', durationMinutes: 300, taskId: tasks[2].id, userId: member.id, date: new Date(Date.now() - 5 * 24 * 60 * 60 * 1000) },
      { description: 'Writing OpenAI SDK configuration files', durationMinutes: 240, taskId: tasks[3].id, userId: member.id, date: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000) },
      { description: 'Refactoring layout files and sidebar toggles', durationMinutes: 150, taskId: tasks[4].id, userId: member.id, date: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000) },
      { description: 'Coding cards layout and Recharts configs', durationMinutes: 120, taskId: tasks[5].id, userId: member.id, date: new Date() },
    ],
  });

  // 11. Activity Logs
  await prisma.activityLog.createMany({
    data: [
      { description: 'Alice Cooper created project "AI DevMate"', actionType: 'CREATE', userId: member.id, workspaceId: workspace.id, projectId: project1.id },
      { description: 'Jane Doe added Bob Smith to "AI DevMate"', actionType: 'UPDATE', userId: owner.id, workspaceId: workspace.id, projectId: project1.id },
      { description: 'Alice Cooper moved Task #3 to COMPLETED', actionType: 'MOVE', userId: member.id, workspaceId: workspace.id, projectId: project1.id, taskId: tasks[2].id },
      { description: 'Alice Cooper started Sprint 2: UI & Core Workflow', actionType: 'UPDATE', userId: member.id, workspaceId: workspace.id, projectId: project1.id },
      { description: 'Bob Smith changed Task #12 from TODO to IN_PROGRESS', actionType: 'MOVE', userId: manager.id, workspaceId: workspace.id, projectId: project1.id, taskId: tasks[11].id },
    ],
  });

  // 12. Messages (Team Slack-Style)
  await prisma.message.createMany({
    data: [
      { content: 'Welcome to the team workspace! Let us keep all general updates in this channel.', channelName: 'general', senderId: owner.id, workspaceId: workspace.id, createdAt: new Date(Date.now() - 10 * 24 * 60 * 60 * 1000) },
      { content: 'Great to be here! I have uploaded the first set of product mockups in the wiki.', channelName: 'general', senderId: manager.id, workspaceId: workspace.id, createdAt: new Date(Date.now() - 9 * 24 * 60 * 60 * 1000) },
      { content: 'I have successfully connected the Prisma schemas to dev SQLite. DB is active.', channelName: 'development', senderId: member.id, workspaceId: workspace.id, createdAt: new Date(Date.now() - 8 * 24 * 60 * 60 * 1000) },
      { content: 'Awesome work Alice! Let us review performance spikes on local joins.', channelName: 'development', senderId: manager.id, workspaceId: workspace.id, createdAt: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000) },
      { content: 'Hello Jane, I noticed the milestone definitions in the agreement are missing a deadline. Can you double check?', recipientId: owner.id, senderId: client.id, workspaceId: workspace.id, createdAt: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000) },
      { content: 'Sure John, looking into that right away.', recipientId: client.id, senderId: owner.id, workspaceId: workspace.id, createdAt: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000) },
    ],
  });

  // 13. Wiki Pages
  const wikiParent = await prisma.wikiPage.create({
    data: {
      title: 'Project Wiki & Guidelines',
      content: '# Welcome to AI DevMate Documentation\nThis workspace contains coding guidelines, architecture graphs, and API endpoints.',
      projectId: project1.id,
      userId: manager.id,
    },
  });

  await prisma.wikiPage.createMany({
    data: [
      {
        title: 'Coding Standards',
        content: '## Style Guidelines\n- Use strict TypeScript\n- Follow DRY components structure\n- Avoid using any types\n- Secure all routes using API middleware.',
        parentId: wikiParent.id,
        projectId: project1.id,
        userId: manager.id,
      },
      {
        title: 'Git Workflow',
        content: '## Branching Rules\n- Main branch requires approval\n- Use clear prefixes: feat/, fix/, docs/\n- Squashing commits before merging is recommended.',
        parentId: wikiParent.id,
        projectId: project1.id,
        userId: member.id,
      },
      {
        title: 'Deployment Guide',
        content: '## Hosting\n- Vercel for Next.js app\n- Neon for cloud PostgreSQL DB\n- Environment variables must be setup inside Vercel console directly.',
        parentId: wikiParent.id,
        projectId: project1.id,
        userId: admin.id,
      },
    ],
  });

  // 14. Meetings
  await prisma.meeting.createMany({
    data: [
      {
        title: 'Daily Standup - Sprint 2 Progress',
        agenda: 'Review Kanban blockers, check risk scores, and align on dashboard release.',
        date: new Date(),
        startTime: '10:00 AM',
        endTime: '10:30 AM',
        notes: 'Bob suggested adding tooltips to the burndown chart. Alice is working on finishing the drag and drop.',
        aiSummary: 'Summary: Daily sync resolving UI layouts. Decisions: 1. Add tooltips. 2. Push AI prioritizing. Action items: Alice - Complete Kanban board dnd; Bob - Finalize client report.',
        projectId: project1.id,
      },
      {
        title: 'Smart City Kickoff Meeting',
        agenda: 'Review water grid specs and align on IoT device connection endpoints.',
        date: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000),
        startTime: '02:00 PM',
        endTime: '03:00 PM',
        notes: 'Reviewed water pressure variables. Standard logs need to structure payloads in JSON formats.',
        aiSummary: 'Summary: Initial kickoff alignment. Decisions: Standard sensor values will map to JSON arrays.',
        projectId: project1.id,
      },
    ],
  });

  // 15. Issues
  await prisma.issue.create({
    data: {
      title: 'Auth Refresh token validation delay',
      description: 'The app stalls for about 2 seconds when changing between workspaces under dashboard views.',
      status: 'OPEN',
      priority: 'HIGH',
      taskId: tasks[11].id,
      projectId: project1.id,
      userId: manager.id,
    },
  });

  // 16. Notifications
  await prisma.notification.createMany({
    data: [
      { title: 'New Task Assigned', message: 'You have been assigned to: Connect AI risk detection prediction engine.', type: 'ASSIGNMENT', read: false, userId: member.id, workspaceId: workspace.id },
      { title: 'Comment Added', message: 'Bob Smith commented on: Develop Kanban drag-and-drop board.', type: 'COMMENT', read: false, userId: member.id, workspaceId: workspace.id },
      { title: 'Milestone Alert', message: 'Project deadline for AI DevMate is approaching in 30 days.', type: 'ALERT', read: true, userId: owner.id, workspaceId: workspace.id },
    ],
  });

  console.log('Seeding completed successfully!');
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
