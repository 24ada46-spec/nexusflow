// --- CLIENT STATE MANAGEMENT ---
const state = {
  user: null,
  activeWorkspace: null,
  activeProject: null,
  activeSprint: null,
  view: 'marketing',      // 'marketing', 'login', 'register', 'workspace'
  subview: 'dashboard',   // 'dashboard', 'projects', 'tasks', 'chat', 'wiki', 'copilot', 'settings'
  activeProjectTab: 'board', // 'board', 'sprints', 'analytics', 'wiki-tab'
  activeChatTarget: { type: 'channel', target: 'general' },
  activeWikiPage: null,
  members: [],            // Workspace members list cached
  projects: [],           // Workspace projects cached
  tasks: [],              // Active project tasks cached
  sprints: [],            // Active project sprints cached
  charts: {}              // Cache of active Chart.js instances
};

// --- API FETCH WRAPPER ---
async function apiFetch(url, options = {}) {
  try {
    const res = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      }
    });

    const data = await res.json();
    if (!res.ok) {
      if (res.status === 401 && state.view === 'workspace') {
        // Session expired, kick out to login
        showNotification('Session Expired', 'Please log in again.', 'alert');
        logoutLocal();
      }
      throw new Error(data.detail || data.error || 'API Error');
    }
    return data;
  } catch (err) {
    console.error(`API Fetch Error (${url}):`, err);
    throw err;
  }
}

// --- DOM READY BINDINGS ---
document.addEventListener('DOMContentLoaded', () => {
  initApp();
  bindEvents();
});

// --- INIT APP & PERSISTENCE CHECK ---
async function initApp() {
  lucide.createIcons();
  
  // Verify cookie session by calling /api/auth/me
  try {
    const res = await apiFetch('/api/auth/me');
    if (res.success && res.data) {
      loginSuccessLocal(res.data);
    } else {
      setView('marketing');
    }
  } catch (err) {
    setView('marketing');
  }
}

// --- VIEW ROUTERS ---
function setView(viewName) {
  state.view = viewName;
  document.querySelectorAll('#app-container > section').forEach(el => {
    el.classList.add('hidden-view');
    el.classList.remove('active-view');
  });

  const activeSection = document.getElementById(`view-${viewName}`);
  if (activeSection) {
    activeSection.classList.remove('hidden-view');
    activeSection.classList.add('active-view');
  }

  // Auto load sidebar data if entering workspace view
  if (viewName === 'workspace') {
    setSubview(state.subview);
  }
}

function setSubview(subviewName) {
  state.subview = subviewName;
  
  // Highlight active nav item
  document.querySelectorAll('.sidebar-nav .nav-item').forEach(el => {
    el.classList.remove('active-nav');
    if (el.dataset.subview === subviewName) {
      el.classList.add('active-nav');
    }
  });

  // Toggle view containers
  document.querySelectorAll('.subview-content > .subview').forEach(el => {
    el.classList.add('hidden-subview');
    el.classList.remove('active-subview');
  });

  const activeSub = document.getElementById(`subview-${subviewName}`);
  if (activeSub) {
    activeSub.classList.remove('hidden-subview');
    activeSub.classList.add('active-subview');
  }

  // Update top title
  const titleMap = {
    dashboard: 'Workspace Overview',
    projects: 'Projects Hub',
    tasks: 'Global Tasks Feed',
    chat: 'Team Collaboration Channels',
    wiki: 'Workspace Wiki',
    copilot: 'AI Copilot Assistant',
    settings: 'Administration Settings'
  };
  document.getElementById('current-view-title').innerText = titleMap[subviewName] || 'Workspace';

  // Load relevant view data
  loadSubviewData(subviewName);
}

// --- ROUTE LOADER ROUTINES ---
function loadSubviewData(subview) {
  if (!state.activeWorkspace) return;

  switch (subview) {
    case 'dashboard':
      loadDashboardStats();
      break;
    case 'projects':
      loadWorkspaceProjects();
      break;
    case 'tasks':
      loadGlobalTasks();
      break;
    case 'chat':
      loadWorkspaceMembers().then(() => loadChatFeed());
      break;
    case 'copilot':
      // Clear copilot box except welcome message if empty
      break;
    case 'settings':
      loadWorkspaceMembers();
      loadSecurityAuditLogs();
      break;
  }
}

// --- EVENT HANDLERS BINDINGS ---
function bindEvents() {
  // Login & Registration view triggers
  document.querySelectorAll('.btn-login-trigger').forEach(el => el.onclick = () => setView('login'));
  document.querySelectorAll('.btn-register-trigger').forEach(el => el.onclick = () => setView('register'));
  
  // Explore Demo Account trigger (marketing cta shortcut)
  document.querySelectorAll('.btn-demo-trigger').forEach(el => el.onclick = () => loginDemoAccount('owner'));

  // Auth Forms Submits
  const formLogin = document.getElementById('form-login');
  if (formLogin) {
    formLogin.onsubmit = async (e) => {
      e.preventDefault();
      const email = document.getElementById('login-email').value;
      const password = document.getElementById('login-password').value;
      try {
        const res = await apiFetch('/api/auth/login', {
          method: 'POST',
          body: JSON.stringify({ email, password })
        });
        if (res.success) {
          // Get user details
          const meRes = await apiFetch('/api/auth/me');
          loginSuccessLocal(meRes.data);
        }
      } catch (err) {
        alert(err.message || 'Invalid Credentials');
      }
    };
  }

  const formRegister = document.getElementById('form-register');
  if (formRegister) {
    formRegister.onsubmit = async (e) => {
      e.preventDefault();
      const name = document.getElementById('register-name').value;
      const email = document.getElementById('register-email').value;
      const password = document.getElementById('register-password').value;
      const inviteCode = document.getElementById('register-invite').value;
      try {
        const res = await apiFetch('/api/auth/register', {
          method: 'POST',
          body: JSON.stringify({ name, email, password, inviteCode: inviteCode || undefined })
        });
        if (res.success) {
          const meRes = await apiFetch('/api/auth/me');
          loginSuccessLocal(meRes.data);
        }
      } catch (err) {
        alert(err.message || 'Registration failed');
      }
    };
  }

  // Logout trigger
  document.getElementById('btn-logout').onclick = async () => {
    try {
      await apiFetch('/api/auth/logout', { method: 'POST' });
    } catch(e) {}
    logoutLocal();
  };

  // Sidebar Subviews Triggers
  document.querySelectorAll('.sidebar-nav .nav-item').forEach(el => {
    el.onclick = () => setSubview(el.dataset.subview);
  });

  // Modal Close buttons
  document.querySelectorAll('.btn-modal-close').forEach(el => {
    el.onclick = () => {
      document.getElementById(el.dataset.modal).classList.add('hidden-modal');
    };
  });

  // Create Project trigger
  document.getElementById('btn-create-project-trigger').onclick = () => {
    document.getElementById('modal-create-project').classList.remove('hidden-modal');
  };

  document.getElementById('form-create-project').onsubmit = async (e) => {
    e.preventDefault();
    const name = document.getElementById('new-project-name').value;
    const description = document.getElementById('new-project-desc').value;
    const priority = document.getElementById('new-project-priority').value;
    const deadline = document.getElementById('new-project-deadline').value;
    try {
      const res = await apiFetch(`/api/projects?workspace_id=${state.activeWorkspace.id}`, {
        method: 'POST',
        body: JSON.stringify({
          name,
          description: description || undefined,
          priority,
          deadline: deadline ? new Date(deadline).toISOString() : undefined
        })
      });
      if (res.success) {
        document.getElementById('modal-create-project').classList.add('hidden-modal');
        document.getElementById('form-create-project').reset();
        loadWorkspaceProjects();
      }
    } catch (err) {
      alert(err.message);
    }
  };

  // Create Task trigger
  document.getElementById('btn-create-task-trigger').onclick = () => {
    // Populate Assignees and Sprints selects
    const assigneeSelect = document.getElementById('new-task-assignee');
    const sprintSelect = document.getElementById('new-task-sprint');
    
    assigneeSelect.innerHTML = '<option value="">Unassigned</option>' + 
      state.members.map(m => `<option value="${m.user_id}">${m.name}</option>`).join('');
    
    sprintSelect.innerHTML = '<option value="">Backlog</option>' + 
      state.sprints.map(s => `<option value="${s.id}">${s.name}</option>`).join('');

    document.getElementById('modal-create-task').classList.remove('hidden-modal');
  };

  document.getElementById('form-create-task').onsubmit = async (e) => {
    e.preventDefault();
    const title = document.getElementById('new-task-title').value;
    const description = document.getElementById('new-task-desc').value;
    const story_points = parseInt(document.getElementById('new-task-points').value) || 0;
    const priority = document.getElementById('new-task-priority').value;
    const assignee_id = document.getElementById('new-task-assignee').value;
    const sprint_id = document.getElementById('new-task-sprint').value;
    const due_date = document.getElementById('new-task-due').value;

    try {
      const res = await apiFetch('/api/tasks', {
        method: 'POST',
        body: JSON.stringify({
          title,
          description: description || undefined,
          story_points,
          priority,
          project_id: state.activeProject.id,
          assignee_id: assignee_id || undefined,
          sprint_id: sprint_id || undefined,
          due_date: due_date ? new Date(due_date).toISOString() : undefined
        })
      });
      if (res.success) {
        document.getElementById('modal-create-task').classList.add('hidden-modal');
        document.getElementById('form-create-task').reset();
        loadProjectTasks(state.activeProject.id);
      }
    } catch (err) {
      alert(err.message);
    }
  };

  // Project Tabs view switcher
  document.querySelectorAll('.project-tab-btn').forEach(btn => {
    btn.onclick = () => {
      document.querySelectorAll('.project-tab-btn').forEach(el => el.classList.remove('active-project-tab'));
      btn.classList.add('active-project-tab');

      document.querySelectorAll('.project-tab-contents > .project-tab').forEach(el => el.classList.add('hidden-tab'));
      const activeTab = document.getElementById(`project-tab-${btn.dataset.tab}`);
      if (activeTab) activeTab.classList.remove('hidden-tab');
      
      state.activeProjectTab = btn.dataset.tab;
      loadProjectTabDetails(btn.dataset.tab);
    };
  });

  // Subtask Add form
  document.getElementById('form-add-subtask').onsubmit = async (e) => {
    e.preventDefault();
    const input = document.getElementById('new-subtask-title');
    const title = input.value;
    const taskId = document.getElementById('modal-task-details').dataset.taskid;
    try {
      const res = await apiFetch('/api/tasks/subtasks', {
        method: 'POST',
        body: JSON.stringify({ title, task_id: taskId })
      });
      if (res.success) {
        input.value = '';
        loadTaskDetails(taskId);
      }
    } catch (err) {
      alert(err.message);
    }
  };

  // Comment Add form
  document.getElementById('form-add-comment').onsubmit = async (e) => {
    e.preventDefault();
    const input = document.getElementById('new-comment-content');
    const content = input.value;
    const taskId = document.getElementById('modal-task-details').dataset.taskid;
    try {
      const res = await apiFetch('/api/tasks/comments', {
        method: 'POST',
        body: JSON.stringify({ content, task_id: taskId })
      });
      if (res.success) {
        input.value = '';
        loadTaskDetails(taskId);
      }
    } catch (err) {
      alert(err.message);
    }
  };

  // Time Log Add form
  document.getElementById('form-add-timelog').onsubmit = async (e) => {
    e.preventDefault();
    const input = document.getElementById('new-timelog-minutes');
    const duration_minutes = parseInt(input.value) || 0;
    const taskId = document.getElementById('modal-task-details').dataset.taskid;
    try {
      const res = await apiFetch('/api/tasks/timelogs', {
        method: 'POST',
        body: JSON.stringify({ duration_minutes, task_id: taskId })
      });
      if (res.success) {
        input.value = '';
        loadTaskDetails(taskId);
      }
    } catch (err) {
      alert(err.message);
    }
  };

  // Task Status Select Change
  document.getElementById('task-detail-status-select').onchange = async (e) => {
    const taskId = document.getElementById('modal-task-details').dataset.taskid;
    const status = e.target.value;
    try {
      await apiFetch(`/api/tasks/${taskId}`, {
        method: 'PATCH',
        body: JSON.stringify({ status })
      });
      loadProjectTasks(state.activeProject.id);
    } catch (err) {
      alert(err.message);
    }
  };

  // Delete Task Trigger
  document.getElementById('btn-delete-task').onclick = async () => {
    const taskId = document.getElementById('modal-task-details').dataset.taskid;
    if (!confirm('Are you sure you want to delete this task?')) return;
    try {
      const res = await apiFetch(`/api/tasks/${taskId}`, { method: 'DELETE' });
      if (res.success) {
        document.getElementById('modal-task-details').classList.add('hidden-modal');
        loadProjectTasks(state.activeProject.id);
      }
    } catch (err) {
      alert(err.message);
    }
  };

  // AI Predict Project Risk trigger
  document.getElementById('btn-ai-risk-trigger').onclick = async () => {
    const btn = document.getElementById('btn-ai-risk-trigger');
    btn.disabled = true;
    btn.innerHTML = '<i data-lucide="loader" class="animate-spin"></i> Analyzing...';
    lucide.createIcons();

    try {
      const res = await apiFetch(`/api/ai/risk/${state.activeProject.id}`, { method: 'POST' });
      if (res.success && res.data) {
        const d = res.data;
        const body = document.getElementById('ai-assess-body');
        
        // Format layout output beautifully
        body.innerHTML = `
          <div class="ai-report">
            <div class="ai-report-header mb-4">
              <span class="text-sm font-semibold text-muted-foreground">Project Health Score</span>
              <div class="flex items-baseline gap-2 mt-1">
                <span class="text-3xl font-extrabold ${d.health_score > 75 ? 'text-green-500' : d.health_score > 50 ? 'text-yellow-500' : 'text-rose-500'}">${d.health_score}/100</span>
                <span class="badge ${d.risk_level === 'HIGH' ? 'badge-high' : d.risk_level === 'MEDIUM' ? 'badge-medium' : 'badge-low'}">${d.risk_level} RISK</span>
              </div>
            </div>
            
            <div class="report-section border-t pt-3 mt-3">
              <h5 class="text-xs font-bold text-muted-foreground uppercase">Detected Risk Factors</h5>
              <ul class="list-disc ml-4 mt-2 text-sm text-primary">
                ${d.risk_factors.map(f => `<li class="mt-1">${f}</li>`).join('')}
              </ul>
            </div>

            <div class="report-section border-t pt-3 mt-3">
              <h5 class="text-xs font-bold text-muted-foreground uppercase">AI Suggested Action Plan</h5>
              <ol class="list-decimal ml-4 mt-2 text-sm text-primary">
                ${d.recommendations.map(r => `<li class="mt-1">${r}</li>`).join('')}
              </ol>
            </div>
            <p class="text-[10px] text-muted-foreground text-right mt-4 italic">Analysis powered by NexusFlow Risk Heuristics Engine.</p>
          </div>
        `;
        document.getElementById('modal-ai-assess').classList.remove('hidden-modal');
      }
    } catch (err) {
      alert('AI Risk Detection failed: ' + err.message);
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<i data-lucide="sparkles"></i> Predict Project Risk';
      lucide.createIcons();
    }
  };

  // AI Task Prioritize Trigger inside modal details
  document.getElementById('btn-ai-prioritize-trigger').onclick = async () => {
    const taskId = document.getElementById('modal-task-details').dataset.taskid;
    const btn = document.getElementById('btn-ai-prioritize-trigger');
    btn.disabled = true;
    btn.innerHTML = '<i data-lucide="loader" class="animate-spin"></i> Analyzing...';
    lucide.createIcons();

    try {
      const res = await apiFetch(`/api/ai/prioritize/${taskId}`, { method: 'POST' });
      if (res.success && res.data) {
        const d = res.data;
        const body = document.getElementById('ai-assess-body');
        
        body.innerHTML = `
          <div class="ai-report">
            <div class="ai-report-header mb-4">
              <span class="text-sm font-semibold text-muted-foreground">AI Recommended Priority</span>
              <div class="flex items-baseline gap-2 mt-1">
                <span class="text-2xl font-extrabold text-primary">${d.recommended_priority}</span>
                <span class="badge badge-urgent">Urgency Score: ${d.urgency_score}/100</span>
              </div>
            </div>
            
            <div class="report-section border-t pt-3 mt-3">
              <h5 class="text-xs font-bold text-muted-foreground uppercase">Supporting Factors</h5>
              <ul class="list-disc ml-4 mt-2 text-sm text-primary">
                ${d.reasons.map(r => `<li class="mt-1">${r}</li>`).join('')}
              </ul>
            </div>

            <div class="report-section border-t pt-3 mt-3">
              <h5 class="text-xs font-bold text-muted-foreground uppercase">Suggested Action</h5>
              <p class="text-sm text-primary mt-2">${d.suggested_action}</p>
            </div>
            <p class="text-[10px] text-muted-foreground text-right mt-4 italic">Analysis powered by NexusFlow Task Intelligence.</p>
          </div>
        `;
        document.getElementById('modal-ai-assess').classList.remove('hidden-modal');
      }
    } catch (err) {
      alert('AI Prioritization failed: ' + err.message);
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<i data-lucide="sparkles"></i> AI Prioritize Task';
      lucide.createIcons();
    }
  };

  // Keyboard Command Palette toggle
  window.onkeydown = (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
      e.preventDefault();
      toggleSearchPalette();
    }
  };

  // Click Search trigger
  document.getElementById('btn-search-trigger').onclick = toggleSearchPalette;
  
  // Search inputs typing filter
  document.getElementById('global-search-input').oninput = (e) => {
    filterSearchResults(e.target.value);
  };

  // Close search on escape
  document.getElementById('modal-search').onclick = (e) => {
    if (e.target === document.getElementById('modal-search')) {
      document.getElementById('modal-search').classList.add('hidden-modal');
    }
  };

  // Chat send form
  document.getElementById('chat-send-form').onsubmit = async (e) => {
    e.preventDefault();
    const input = document.getElementById('chat-message-input');
    const content = input.value;
    const body = { content, workspace_id: state.activeWorkspace.id };
    
    if (state.activeChatTarget.type === 'channel') {
      body.channel_name = state.activeChatTarget.target;
    } else {
      body.recipient_id = state.activeChatTarget.target;
    }

    try {
      const res = await apiFetch(`/api/workspace/${state.activeWorkspace.id}/chat`, {
        method: 'POST',
        body: JSON.stringify(body)
      });
      if (res.success) {
        input.value = '';
        loadChatFeed();
      }
    } catch (err) {
      alert(err.message);
    }
  };

  // AI Copilot ask form
  document.getElementById('copilot-send-form').onsubmit = async (e) => {
    e.preventDefault();
    const input = document.getElementById('copilot-query-input');
    const question = input.value;
    input.value = '';

    // Append user message immediately
    appendCopilotMessage(question, 'user');

    // Loading status indicators
    const loadingId = appendCopilotMessage('Copilot is typing...', 'ai loading');

    try {
      const res = await apiFetch('/api/ai/copilot', {
        method: 'POST',
        body: JSON.stringify({ question })
      });
      if (res.success && res.data) {
        // Remove loading and append reply
        document.getElementById(loadingId).remove();
        appendCopilotMessage(res.data.reply, 'ai');
      }
    } catch (err) {
      document.getElementById(loadingId).remove();
      appendCopilotMessage('AI Copilot failed to analyze your query.', 'ai');
    }
  };

  // Preset suggestions trigger in Copilot view
  document.getElementById('copilot-chat-box').onclick = (e) => {
    if (e.target.classList.contains('suggestion-item')) {
      const question = e.target.innerText.replace(/"/g, '');
      document.getElementById('copilot-query-input').value = question;
      document.getElementById('copilot-send-form').requestSubmit();
    }
  };

  // Invite Workspace Member trigger
  document.getElementById('btn-invite-member-trigger').onclick = () => {
    document.getElementById('modal-invite-member').classList.remove('hidden-modal');
  };

  document.getElementById('form-invite-member').onsubmit = async (e) => {
    e.preventDefault();
    const email = document.getElementById('invite-email').value;
    const role = document.getElementById('invite-role').value;
    const department = document.getElementById('invite-dept').value;

    try {
      const res = await apiFetch(`/api/workspace/${state.activeWorkspace.id}/members/invite`, {
        method: 'POST',
        body: JSON.stringify({ email, role, department: department || undefined })
      });
      if (res.success) {
        document.getElementById('modal-invite-member').classList.add('hidden-modal');
        document.getElementById('form-invite-member').reset();
        loadWorkspaceMembers();
      }
    } catch (err) {
      alert(err.message);
    }
  };

  // Wiki Page creation
  document.getElementById('btn-create-wiki-trigger').onclick = () => {
    // Show edit view empty
    document.getElementById('wiki-editor-view').classList.add('hidden');
    const form = document.getElementById('wiki-edit-form');
    form.classList.remove('hidden');
    
    // Clear form and mark as NEW page
    form.dataset.pageid = 'new';
    document.getElementById('wiki-title-input').value = '';
    document.getElementById('wiki-content-input').value = '';
  };

  // Wiki Cancel edit
  document.getElementById('btn-cancel-wiki').onclick = () => {
    document.getElementById('wiki-edit-form').classList.add('hidden');
    document.getElementById('wiki-editor-view').classList.remove('hidden');
  };

  // Wiki Edit trigger
  document.getElementById('btn-edit-wiki').onclick = () => {
    document.getElementById('wiki-editor-view').classList.add('hidden');
    const form = document.getElementById('wiki-edit-form');
    form.classList.remove('hidden');
    
    form.dataset.pageid = state.activeWikiPage.id;
    document.getElementById('wiki-title-input').value = state.activeWikiPage.title;
    document.getElementById('wiki-content-input').value = state.activeWikiPage.content;
  };

  // Wiki Form submit
  document.getElementById('wiki-edit-form').onsubmit = async (e) => {
    e.preventDefault();
    const form = document.getElementById('wiki-edit-form');
    const title = document.getElementById('wiki-title-input').value;
    const content = document.getElementById('wiki-content-input').value;
    const pageId = form.dataset.pageid;

    try {
      if (pageId === 'new') {
        // Create new wiki page
        const res = await apiFetch(`/api/projects/${state.activeProject.id}/wiki`, {
          method: 'POST',
          body: JSON.stringify({ title, content, project_id: state.activeProject.id })
        });
        if (res.success) {
          form.classList.add('hidden');
          document.getElementById('wiki-editor-view').classList.remove('hidden');
          loadProjectWikis(state.activeProject.id);
        }
      } else {
        // Update existing page
        const res = await apiFetch(`/api/wiki/${pageId}`, {
          method: 'PATCH',
          body: JSON.stringify({ title, content })
        });
        if (res.success) {
          form.classList.add('hidden');
          document.getElementById('wiki-editor-view').classList.remove('hidden');
          loadProjectWikis(state.activeProject.id);
        }
      }
    } catch (err) {
      alert(err.message);
    }
  };

  // Notifications Bell click
  document.getElementById('btn-notifications-trigger').onclick = (e) => {
    e.stopPropagation();
    const dropdown = document.getElementById('notifications-dropdown');
    dropdown.classList.toggle('hidden');
    if (!dropdown.classList.contains('hidden')) {
      loadNotificationsFeed();
    }
  };

  // Dismiss bell dropdown on document click
  document.addEventListener('click', () => {
    document.getElementById('notifications-dropdown').classList.add('hidden');
  });

  // Mark all notifications read
  document.getElementById('btn-mark-all-read').onclick = async (e) => {
    e.stopPropagation();
    try {
      await apiFetch(`/api/notifications/mark-all-read?workspace_id=${state.activeWorkspace.id}`, { method: 'PATCH' });
      loadNotificationsFeed();
    } catch(err) {}
  };
}

// --- LOCAL AUTH STORES ---
function loginSuccessLocal(userData) {
  state.user = userData;
  // Use first workspace as active default
  if (userData.workspaces && userData.workspaces.length > 0) {
    state.activeWorkspace = userData.workspaces[0];
  } else {
    // Fallback stub
    state.activeWorkspace = { id: userData.workspaceId, name: `${userData.name}'s Workspace` };
  }

  document.getElementById('user-name').innerText = userData.name;
  document.getElementById('active-workspace-name').innerText = state.activeWorkspace.name;
  if (userData.avatar_url) {
    document.getElementById('user-avatar').src = userData.avatar_url;
  }
  
  // Set role title
  const workspaceRole = state.activeWorkspace.role || 'Member';
  document.getElementById('user-role').innerText = workspaceRole.charAt(0).toUpperCase() + workspaceRole.slice(1).toLowerCase();

  // Load backend data cache
  loadWorkspaceMembers();
  loadWorkspaceProjects();

  setView('workspace');
}

function logoutLocal() {
  state.user = null;
  state.activeWorkspace = null;
  state.activeProject = null;
  setView('marketing');
}

// --- DEMO ACCOUNTS HELPER ---
async function loginDemoAccount(role) {
  const accountsMap = {
    owner: 'owner@nexusflow.demo',
    manager: 'manager@nexusflow.demo',
    member: 'member@nexusflow.demo',
    client: 'client@nexusflow.demo'
  };
  const email = accountsMap[role] || accountsMap.owner;
  try {
    const res = await apiFetch('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password: 'password123' })
    });
    if (res.success) {
      const meRes = await apiFetch('/api/auth/me');
      loginSuccessLocal(meRes.data);
    }
  } catch (err) {
    alert('Demo Login failed: ' + err.message);
  }
}

// --- RENDER DASHBOARD ---
async function loadDashboardStats() {
  try {
    const res = await apiFetch(`/api/workspace/${state.activeWorkspace.id}/dashboard-stats`);
    if (res.success && res.data) {
      const d = res.data;
      
      // Update stats numbers
      document.getElementById('metric-productivity').innerText = `${d.productivity_score}/100`;
      document.getElementById('metric-health').innerText = `${Math.round(d.project_health)}/100`;
      document.getElementById('metric-projects').innerText = d.active_projects;
      document.getElementById('metric-completed').innerText = `${d.completed_rate}%`;

      // Render upcoming deadlines
      const deadlinesBox = document.getElementById('dashboard-deadlines-list');
      if (d.upcoming_deadlines.length === 0) {
        deadlinesBox.innerHTML = '<div class="text-xs text-muted-foreground p-3 text-center">No upcoming deadlines this week.</div>';
      } else {
        deadlinesBox.innerHTML = d.upcoming_deadlines.map(t => `
          <div class="list-item">
            <div>
              <span class="font-semibold text-primary cursor-pointer" onclick="openTaskDetailsModal('${t.task_id}')">${t.title}</span>
              <span class="text-xs text-muted-foreground block mt-1">Project: ${t.project_name}</span>
            </div>
            <div class="flex items-center gap-2">
              <span class="badge ${t.priority === 'HIGH' || t.priority === 'URGENT' ? 'badge-high' : 'badge-medium'}">${t.priority}</span>
              <span class="text-xs text-muted-foreground">${t.due_date}</span>
            </div>
          </div>
        `).join('');
      }

      // Render audit activity feed
      const activityBox = document.getElementById('dashboard-activities-list');
      if (d.recent_activity.length === 0) {
        activityBox.innerHTML = '<div class="text-xs text-muted-foreground p-3 text-center">No recent activity logs.</div>';
      } else {
        activityBox.innerHTML = d.recent_activity.map(a => `
          <div class="list-item">
            <div>
              <span class="font-semibold text-primary">${a.user_name}</span>
              <span class="text-muted-foreground"> ${a.description}</span>
            </div>
            <span class="text-xs text-muted-foreground">${a.created_at}</span>
          </div>
        `).join('');
      }

      // Draw Workload Chart.js Chart
      renderWorkloadChart(d.workload_distribution);
    }
  } catch(err) {
    console.error('Failed to load dashboard metrics:', err);
  }
}

// --- RENDER WORKLOAD CHART ---
function renderWorkloadChart(workloadMap) {
  const ctx = document.getElementById('chart-dashboard-workload').getContext('2d');
  
  // Destroy old instance if exists
  if (state.charts.workload) {
    state.charts.workload.destroy();
  }

  const labels = Object.keys(workloadMap);
  const values = Object.values(workloadMap);

  state.charts.workload = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Active Tasks',
        data: values,
        backgroundColor: 'rgba(139, 92, 246, 0.65)',
        borderColor: 'rgba(139, 92, 246, 1)',
        borderWidth: 1,
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          beginAtZero: true,
          grid: { color: 'rgba(255, 255, 255, 0.05)' },
          ticks: { stepSize: 1, color: '#94a3b8' }
        },
        x: {
          grid: { display: false },
          ticks: { color: '#94a3b8' }
        }
      },
      plugins: {
        legend: { display: false }
      }
    }
  });
}

// --- LOAD PROJECTS LIST ---
async function loadWorkspaceProjects() {
  try {
    const res = await apiFetch(`/api/projects?workspace_id=${state.activeWorkspace.id}`);
    if (res.success && res.data) {
      state.projects = res.data;
      const listGrid = document.getElementById('projects-list-grid');
      
      if (res.data.length === 0) {
        listGrid.innerHTML = '<div class="text-center p-8 text-muted-foreground w-full">No projects created yet. Let’s create one!</div>';
        return;
      }

      listGrid.innerHTML = res.data.map(p => `
        <div class="project-card glass shadow-sm" onclick="openProjectDetails('${p.id}')">
          <div class="project-card-header">
            <h3>${p.name}</h3>
            <span class="badge ${p.priority === 'HIGH' || p.priority === 'URGENT' ? 'badge-high' : 'badge-medium'}">${p.priority}</span>
          </div>
          <p class="text-xs text-muted-foreground mt-1 line-clamp-2">${p.description || 'No description provided.'}</p>
          <div class="mt-4">
            <div class="flex justify-between text-xs text-muted-foreground mb-1">
              <span>Task Completion</span>
              <span>${p.completed_count}/${p.task_count} tasks (${p.completion_percentage}%)</span>
            </div>
            <div class="project-progress-bar">
              <div class="progress-fill" style="width: ${p.completion_percentage}%"></div>
            </div>
          </div>
          <div class="project-card-footer mt-4">
            <div><i data-lucide="sparkles" class="w-3 h-3 text-primary"></i> <span>Active Sprints: ${p.active_sprint || 'None'}</span></div>
            <div><i data-lucide="alert-triangle" class="w-3 h-3 text-yellow-500"></i> <span>Issues: ${p.issues_count}</span></div>
          </div>
        </div>
      `).join('');
      
      lucide.createIcons();
    }
  } catch(err) {
    console.error('Failed to load projects:', err);
  }
}

// --- OPEN PROJECT DETAIL TAB ---
async function openProjectDetails(projectId) {
  try {
    const res = await apiFetch(`/api/projects/${projectId}`);
    if (res.success && res.data) {
      state.activeProject = res.data;
      
      // Update detail layout views labels
      document.getElementById('detail-project-name').innerText = res.data.name;
      document.getElementById('detail-project-desc').innerText = res.data.description || 'No description.';

      // Activate subview project detail
      setSubview('project-details');
      
      // Reset sub tabs (default to Board)
      document.querySelectorAll('.project-tab-btn').forEach(btn => {
        btn.classList.remove('active-project-tab');
        if (btn.dataset.tab === 'board') btn.classList.add('active-project-tab');
      });
      document.querySelectorAll('.project-tab-contents > .project-tab').forEach(el => el.classList.add('hidden-tab'));
      document.getElementById('project-tab-board').classList.remove('hidden-tab');
      
      // Load board tasks
      loadProjectTabDetails('board');
    }
  } catch(err) {
    alert('Failed to load project details: ' + err.message);
  }
}

// --- TAB LOADER HELPER ---
function loadProjectTabDetails(tab) {
  if (!state.activeProject) return;

  switch (tab) {
    case 'board':
      loadProjectTasks(state.activeProject.id);
      break;
    case 'sprints':
      loadProjectSprints(state.activeProject.id);
      break;
    case 'analytics':
      loadProjectAnalytics(state.activeProject.id);
      break;
    case 'wiki-tab':
      loadProjectWikis(state.activeProject.id);
      break;
  }
}

// --- LOAD PROJECT KANBAN TASKS ---
async function loadProjectTasks(projectId) {
  try {
    const res = await apiFetch(`/api/tasks?project_id=${projectId}`);
    if (res.success && res.data) {
      state.tasks = res.data;
      
      // Render columns
      const cols = {
        TODO: document.getElementById('tasks-todo'),
        IN_PROGRESS: document.getElementById('tasks-inprogress'),
        CODE_REVIEW: document.getElementById('tasks-codereview'),
        TESTING: document.getElementById('tasks-testing'),
        COMPLETED: document.getElementById('tasks-completed')
      };

      // Clear columns
      Object.values(cols).forEach(el => el.innerHTML = '');

      // Counters map
      const counts = { TODO: 0, IN_PROGRESS: 0, CODE_REVIEW: 0, TESTING: 0, COMPLETED: 0 };

      res.data.forEach(t => {
        counts[t.status] = (counts[t.status] || 0) + 1;
        const col = cols[t.status];
        if (col) {
          col.innerHTML += `
            <div class="task-card card glass shadow-sm" draggable="true" data-taskid="${t.id}">
              <div class="flex justify-between items-start gap-2">
                <h4 class="cursor-pointer hover:underline" onclick="openTaskDetailsModal('${t.id}')">${t.title}</h4>
              </div>
              <div class="flex flex-wrap gap-1 mt-2">
                ${t.labels.map(l => `<span class="badge" style="background-color: ${l.color}25; color: ${l.color}">${l.name}</span>`).join('')}
              </div>
              <div class="task-card-footer mt-4">
                <span class="badge ${t.priority === 'HIGH' || t.priority === 'URGENT' ? 'badge-high' : 'badge-medium'}">${t.priority}</span>
                <div class="assignee">
                  <span class="text-xs font-medium">${t.assignee_name}</span>
                  ${t.assignee_avatar ? `<img src="${t.assignee_avatar}" alt="Avatar">` : '<i data-lucide="user" class="w-4 h-4 text-muted-foreground"></i>'}
                </div>
              </div>
            </div>
          `;
        }
      });

      // Update badges numbers
      document.getElementById('count-todo').innerText = counts.TODO;
      document.getElementById('count-inprogress').innerText = counts.IN_PROGRESS;
      document.getElementById('count-codereview').innerText = counts.CODE_REVIEW;
      document.getElementById('count-testing').innerText = counts.TESTING;
      document.getElementById('count-completed').innerText = counts.COMPLETED;

      lucide.createIcons();

      // Bind Kanban Drag & Drop Events
      bindKanbanDragDrop();
    }
  } catch(err) {
    console.error('Failed to load project tasks:', err);
  }
}

// --- KANBAN DRAG & DROP HANDLERS (VANILLA HTML5 API) ---
function bindKanbanDragDrop() {
  const cards = document.querySelectorAll('.task-card');
  const columns = document.querySelectorAll('.kanban-col');

  cards.forEach(card => {
    card.ondragstart = (e) => {
      e.dataTransfer.setData('text/plain', card.dataset.taskid);
      card.style.opacity = '0.5';
    };

    card.ondragend = () => {
      card.style.opacity = '1';
    };
  });

  columns.forEach(col => {
    col.ondragover = (e) => {
      e.preventDefault();
      col.classList.add('drag-hover');
    };

    col.ondragleave = () => {
      col.classList.remove('drag-hover');
    };

    col.ondrop = async (e) => {
      e.preventDefault();
      col.classList.remove('drag-hover');
      const taskId = e.dataTransfer.getData('text/plain');
      const targetStatus = col.dataset.status;

      if (taskId && targetStatus) {
        // Optimistic UI updates
        const card = document.querySelector(`.task-card[data-taskid="${taskId}"]`);
        if (card) {
          col.querySelector('.kanban-tasks').appendChild(card);
        }

        // Call backend API PATCH task status
        try {
          await apiFetch(`/api/tasks/${taskId}`, {
            method: 'PATCH',
            body: JSON.stringify({ status: targetStatus })
          });
          // Reload board to calculate correct indicators counts
          loadProjectTasks(state.activeProject.id);
        } catch (err) {
          alert('Failed to update task status: ' + err.message);
          loadProjectTasks(state.activeProject.id);
        }
      }
    };
  });
}

// --- OPEN TASK DETAIL MODAL ---
async function openTaskDetailsModal(taskId) {
  try {
    const res = await apiFetch(`/api/tasks/${taskId}`);
    if (res.success && res.data) {
      const t = res.data;
      const modal = document.getElementById('modal-task-details');
      modal.dataset.taskid = t.id;

      // Update titles/content
      document.getElementById('task-detail-title').innerText = t.title;
      document.getElementById('task-detail-desc').innerText = t.description || 'No description provided.';
      document.getElementById('task-detail-points').innerText = `${t.story_points} SP`;
      document.getElementById('task-detail-assignee').innerText = t.assignee_name;
      document.getElementById('task-detail-due').innerText = t.due_date || 'No due date';
      
      // Calculate hours logged
      const totalMinutes = t.time_logs.reduce((acc, log) => acc + log.duration_minutes, 0);
      document.getElementById('task-detail-time').innerText = `${roundHours(totalMinutes)} hrs`;

      // Status selector
      document.getElementById('task-detail-status-select').value = t.status;

      // Priority badge style
      const pBadge = document.getElementById('task-detail-priority-badge');
      pBadge.innerText = t.priority;
      pBadge.className = 'badge ' + (t.priority === 'HIGH' || t.priority === 'URGENT' ? 'badge-high' : 'badge-medium');

      // Subtasks checklist render
      const subtasksBox = document.getElementById('task-detail-subtasks');
      if (t.subtasks.length === 0) {
        subtasksBox.innerHTML = '<span class="text-xs text-muted-foreground block py-1">No items created.</span>';
      } else {
        subtasksBox.innerHTML = t.subtasks.map(sub => `
          <div class="subtask-item">
            <input type="checkbox" ${sub.completed ? 'checked' : ''} onchange="toggleSubtaskStatus('${sub.id}', this.checked)">
            <span class="${sub.completed ? 'line-through text-muted-foreground' : ''}">${sub.title}</span>
          </div>
        `).join('');
      }

      // Comments discussion render
      const commentsBox = document.getElementById('task-detail-comments');
      if (t.comments.length === 0) {
        commentsBox.innerHTML = '<span class="text-xs text-muted-foreground block py-2">No comments posted yet.</span>';
      } else {
        commentsBox.innerHTML = t.comments.map(c => `
          <div class="comment-item">
            <div class="comment-item-header">
              <span>${c.user_name}</span>
              <span>${c.created_at}</span>
            </div>
            <p class="text-sm">${c.content}</p>
          </div>
        `).join('');
      }

      modal.classList.remove('hidden-modal');
    }
  } catch(err) {
    alert('Failed to load task details: ' + err.message);
  }
}

async function toggleSubtaskStatus(subtaskId, checked) {
  try {
    const res = await apiFetch(`/api/tasks/subtasks/${subtaskId}`, {
      method: 'PATCH',
      body: JSON.stringify({ completed: checked })
    });
    if (res.success) {
      const taskId = document.getElementById('modal-task-details').dataset.taskid;
      loadTaskDetails(taskId);
      loadProjectTasks(state.activeProject.id);
    }
  } catch(err) {
    alert(err.message);
  }
}

// Reload detail fields wrapper (helps avoid full page refresh on comments/subtasks updates)
async function loadTaskDetails(taskId) {
  try {
    const res = await apiFetch(`/api/tasks/${taskId}`);
    if (res.success && res.data) {
      const t = res.data;
      
      const totalMinutes = t.time_logs.reduce((acc, log) => acc + log.duration_minutes, 0);
      document.getElementById('task-detail-time').innerText = `${roundHours(totalMinutes)} hrs`;

      const subtasksBox = document.getElementById('task-detail-subtasks');
      if (t.subtasks.length === 0) {
        subtasksBox.innerHTML = '<span class="text-xs text-muted-foreground block py-1">No items created.</span>';
      } else {
        subtasksBox.innerHTML = t.subtasks.map(sub => `
          <div class="subtask-item">
            <input type="checkbox" ${sub.completed ? 'checked' : ''} onchange="toggleSubtaskStatus('${sub.id}', this.checked)">
            <span class="${sub.completed ? 'line-through text-muted-foreground' : ''}">${sub.title}</span>
          </div>
        `).join('');
      }

      const commentsBox = document.getElementById('task-detail-comments');
      if (t.comments.length === 0) {
        commentsBox.innerHTML = '<span class="text-xs text-muted-foreground block py-2">No comments posted yet.</span>';
      } else {
        commentsBox.innerHTML = t.comments.map(c => `
          <div class="comment-item">
            <div class="comment-item-header">
              <span>${c.user_name}</span>
              <span>${c.created_at}</span>
            </div>
            <p class="text-sm">${c.content}</p>
          </div>
        `).join('');
      }
    }
  } catch(e) {}
}

// --- SPRINTS SUB TAB RENDER ---
async function loadProjectSprints(projectId) {
  try {
    const res = await apiFetch(`/api/projects/${projectId}/sprints`);
    if (res.success && res.data) {
      state.sprints = res.data;
      const accordion = document.getElementById('sprints-accordion');
      
      if (res.data.length === 0) {
        accordion.innerHTML = '<div class="text-center p-8 text-muted-foreground">No Sprints scheduled yet. Let’s plan a sprint!</div>';
        return;
      }

      accordion.innerHTML = res.data.map(s => {
        const completionRate = s.total_points > 0 ? Math.round(s.completed_points / s.total_points * 100) : 0;
        
        return `
          <div class="sprint-card card glass">
            <div class="sprint-summary-row" onclick="toggleSprintTasksList('${s.id}')">
              <div class="sprint-summary-left">
                <i data-lucide="chevron-right" id="icon-sprint-toggle-${s.id}"></i>
                <div>
                  <h4>${s.name}</h4>
                  <span class="sprint-dates">${s.start_date || 'No Start'} — ${s.end_date || 'No End'}</span>
                </div>
                <span class="badge ${s.status === 'ACTIVE' ? 'badge-urgent glow-active' : s.status === 'COMPLETED' ? 'badge-low' : 'badge-medium'}">${s.status}</span>
              </div>
              <div class="sprint-summary-right">
                <span class="sprint-points-gauge">Points: ${s.completed_points}/${s.total_points} SP (${completionRate}%)</span>
                ${s.status === 'PLANNED' ? `<button onclick="startSprintAction('${s.id}', event)" class="btn btn-primary btn-sm">Start Sprint</button>` : ''}
                ${s.status === 'ACTIVE' ? `<button onclick="completeSprintAction('${s.id}', event)" class="btn btn-secondary btn-sm">Complete Sprint</button>` : ''}
              </div>
            </div>
            <!-- Expanded Sprint tasks area -->
            <div id="sprint-tasks-list-${s.id}" class="sprint-details hidden mt-4 pt-4 border-t">
              <div class="table-container">
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>Title</th>
                      <th>Priority</th>
                      <th>Status</th>
                      <th>Assignee</th>
                      <th>Story Points</th>
                    </tr>
                  </thead>
                  <tbody id="sprint-tasks-table-body-${s.id}">
                    <!-- Loaded dynamically -->
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        `;
      }).join('');

      lucide.createIcons();
    }
  } catch(err) {
    console.error('Failed to load project sprints:', err);
  }
}

// Toggle sprint accordion section
async function toggleSprintTasksList(sprintId) {
  const details = document.getElementById(`sprint-tasks-list-${sprintId}`);
  const icon = document.getElementById(`icon-sprint-toggle-${sprintId}`);
  
  details.classList.toggle('hidden');
  if (details.classList.contains('hidden')) {
    icon.style.transform = 'rotate(0deg)';
  } else {
    icon.style.transform = 'rotate(90deg)';
    
    // Load tasks for this sprint
    try {
      const res = await apiFetch(`/api/tasks?project_id=${state.activeProject.id}&sprint_id=${sprintId}`);
      if (res.success && res.data) {
        const tbody = document.getElementById(`sprint-tasks-table-body-${sprintId}`);
        if (res.data.length === 0) {
          tbody.innerHTML = '<tr><td colspan="5" class="text-center text-xs text-muted-foreground p-3">No tasks added to this sprint yet.</td></tr>';
          return;
        }

        tbody.innerHTML = res.data.map(t => `
          <tr>
            <td><span class="font-semibold text-primary cursor-pointer hover:underline" onclick="openTaskDetailsModal('${t.id}')">${t.title}</span></td>
            <td><span class="badge ${t.priority === 'HIGH' || t.priority === 'URGENT' ? 'badge-high' : 'badge-medium'}">${t.priority}</span></td>
            <td>${t.status}</td>
            <td>${t.assignee_name}</td>
            <td><strong>${t.story_points} SP</strong></td>
          </tr>
        `).join('');
      }
    } catch(e) {}
  }
}

async function startSprintAction(sprintId, e) {
  e.stopPropagation();
  if (!confirm('Do you want to start this sprint? This will activate tracking.')) return;
  try {
    const res = await apiFetch(`/api/sprints/${sprintId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status: 'ACTIVE', start_date: new Date().toISOString() })
    });
    if (res.success) {
      loadProjectSprints(state.activeProject.id);
    }
  } catch(err) {
    alert(err.message);
  }
}

async function completeSprintAction(sprintId, e) {
  e.stopPropagation();
  if (!confirm('Complete this active sprint? Incomplete tasks will return to backlog.')) return;
  try {
    const res = await apiFetch(`/api/sprints/${sprintId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status: 'COMPLETED', end_date: new Date().toISOString() })
    });
    if (res.success) {
      loadProjectSprints(state.activeProject.id);
    }
  } catch(err) {
    alert(err.message);
  }
}

// --- ANALYTICS SUB TAB RENDER ---
async function loadProjectAnalytics(projectId) {
  try {
    const res = await apiFetch(`/api/projects/${projectId}/analytics`);
    if (res.success && res.data) {
      const d = res.data;
      
      // Draw status pie chart
      renderStatusPieChart(d.status_distribution);
      
      // Draw velocity velocity chart
      renderVelocityChart(d.velocity_data);
    }
  } catch(err) {
    console.error('Failed to load project analytics:', err);
  }
}

function renderStatusPieChart(distribution) {
  const ctx = document.getElementById('chart-task-status-pie').getContext('2d');
  if (state.charts.statusPie) {
    state.charts.statusPie.destroy();
  }

  const labels = Object.keys(distribution);
  const values = Object.values(distribution);

  state.charts.statusPie = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: values,
        backgroundColor: [
          '#6B7280', // BACKLOG
          '#3B82F6', // TODO
          '#6366F1', // IN_PROGRESS
          '#8B5CF6', // CODE_REVIEW
          '#D946EF', // TESTING
          '#10B981'  // COMPLETED
        ],
        borderWidth: 1,
        borderColor: '#1e293b'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'right',
          labels: { color: '#94a3b8', font: { size: 11 } }
        }
      }
    }
  });
}

function renderVelocityChart(velocityList) {
  const ctx = document.getElementById('chart-sprint-velocity').getContext('2d');
  if (state.charts.velocity) {
    state.charts.velocity.destroy();
  }

  const labels = velocityList.map(v => v.sprint_name);
  const values = velocityList.map(v => v.velocity);

  state.charts.velocity = new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels.length > 0 ? labels : ['No sprint data'],
      datasets: [{
        label: 'Velocity (Story Points Completed)',
        data: values.length > 0 ? values : [0],
        backgroundColor: 'rgba(99, 102, 241, 0.2)',
        borderColor: 'rgba(99, 102, 241, 1)',
        borderWidth: 2,
        tension: 0.2,
        fill: true
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          beginAtZero: true,
          grid: { color: 'rgba(255, 255, 255, 0.05)' },
          ticks: { color: '#94a3b8' }
        },
        x: {
          grid: { display: false },
          ticks: { color: '#94a3b8' }
        }
      }
    }
  });
}

// --- WIKI PAGES SUB TAB RENDER ---
async function loadProjectWikis(projectId) {
  try {
    const res = await apiFetch(`/api/projects/${projectId}/wiki`);
    if (res.success && res.data) {
      const list = document.getElementById('wiki-pages-list');
      
      if (res.data.length === 0) {
        list.innerHTML = '<span class="text-xs text-muted-foreground block p-3">No documents yet.</span>';
        document.getElementById('wiki-active-title').innerText = 'Documentation Wiki';
        document.getElementById('wiki-active-body').innerHTML = 'Document setups guidelines using the editor.';
        document.getElementById('btn-edit-wiki').classList.add('hidden');
        return;
      }

      // Populate navigation
      list.innerHTML = res.data.map((p, idx) => `
        <button class="wiki-nav-link ${idx === 0 ? 'active-wiki-link' : ''}" onclick="selectWikiPageDetails('${p.id}', this)">
          ${p.title}
        </button>
      `).join('');

      // Open first page
      selectWikiPageDetails(res.data[0].id);
    }
  } catch(err) {
    console.error('Failed to load project wiki:', err);
  }
}

async function selectWikiPageDetails(pageId, btnElement = null) {
  // Highlight nav
  if (btnElement) {
    document.querySelectorAll('.wiki-pages-nav .wiki-nav-link').forEach(el => el.classList.remove('active-wiki-link'));
    btnElement.classList.add('active-wiki-link');
  }

  // Load content
  const pages = state.tasks; // (Actually, in API response caching it was stored, let's find in project detail wikis cached)
  // Or fetch details directly. We can query or find in local caches. Let's find from local wiki page fetch
  try {
    const res = await apiFetch(`/api/projects/${state.activeProject.id}/wiki`);
    const page = res.data.find(p => p.id === pageId);
    if (page) {
      state.activeWikiPage = page;
      document.getElementById('wiki-active-title').innerText = page.title;
      // Convert markdown headers/lists to simple HTML for presentation stubs
      document.getElementById('wiki-active-body').innerHTML = formatMarkdown(page.content);
      
      const editBtn = document.getElementById('btn-edit-wiki');
      editBtn.classList.remove('hidden');
    }
  } catch(e) {}
}

// --- GLOBAL TASKS FEED VIEW ---
async function loadGlobalTasks() {
  // Queries tasks for all projects in active workspace
  try {
    const res = await apiFetch(`/api/projects?workspace_id=${state.activeWorkspace.id}`);
    if (res.success && res.data) {
      const tbody = document.getElementById('global-tasks-table-body');
      tbody.innerHTML = '';
      
      if (res.data.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">No projects or tasks to show.</td></tr>';
        return;
      }

      for (const p of res.data) {
        const taskRes = await apiFetch(`/api/tasks?project_id=${p.id}`);
        if (taskRes.success && taskRes.data) {
          taskRes.data.forEach(t => {
            tbody.innerHTML += `
              <tr>
                <td><span class="font-semibold text-primary cursor-pointer hover:underline" onclick="openTaskDetailsModal('${t.id}')">${t.title}</span></td>
                <td>${p.name}</td>
                <td><span class="badge ${t.priority === 'HIGH' || t.priority === 'URGENT' ? 'badge-high' : 'badge-medium'}">${t.priority}</span></td>
                <td>${t.status}</td>
                <td>${t.assignee_name}</td>
                <td>${t.due_date || 'No Date'}</td>
              </tr>
            `;
          });
        }
      }
    }
  } catch(e) {}
}

// --- TEAM COLLABORATION CHAT VIEW ---
async function loadChatFeed() {
  const target = state.activeChatTarget;
  
  // Highlighting active button target
  document.querySelectorAll('.chat-sidebar .chat-target-btn').forEach(btn => {
    btn.classList.remove('active-chat-target');
    if (btn.dataset.type === target.type && btn.dataset.target === target.target) {
      btn.classList.add('active-chat-target');
    }
  });

  // Updating Chat title label
  const label = target.type === 'channel' ? `# ${target.target}` : `Direct Message`;
  document.getElementById('active-chat-title').innerText = label;

  try {
    let url = `/api/workspace/${state.activeWorkspace.id}/chat?`;
    if (target.type === 'channel') {
      url += `channel_name=${target.target}`;
    } else {
      url += `recipient_id=${target.target}`;
    }

    const res = await apiFetch(url);
    if (res.success && res.data) {
      const box = document.getElementById('chat-messages-box');
      box.innerHTML = '';
      
      if (res.data.length === 0) {
        box.innerHTML = '<div class="text-xs text-muted-foreground p-3 text-center">No messages in this chat. Start the conversation!</div>';
      } else {
        box.innerHTML = res.data.map(m => `
          <div class="chat-msg">
            <img src="${m.sender_avatar || 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150'}" alt="Avatar">
            <div class="msg-bubble">
              <div class="msg-header">
                <span class="msg-sender">${m.sender_name}</span>
                <span class="msg-time">${m.created_at}</span>
              </div>
              <p class="text-sm text-primary">${m.content}</p>
            </div>
          </div>
        `).join('');
      }

      // Auto scroll to bottom
      box.scrollTop = box.scrollHeight;
    }
  } catch(e) {}

  // Render Direct Messages users list in chat sidebar
  const dmBox = document.getElementById('chat-dm-list');
  // Filter out currently logged-in user
  const otherMembers = state.members.filter(m => m.user_id !== state.user.id);
  dmBox.innerHTML = otherMembers.map(m => `
    <button class="chat-target-btn ${target.type === 'dm' && target.target === m.user_id ? 'active-chat-target' : ''}" 
      data-type="dm" data-target="${m.user_id}" onclick="selectChatTargetLocal('dm', '${m.user_id}')">
      ● ${m.name}
    </button>
  `).join('');
}

function selectChatTargetLocal(type, target) {
  state.activeChatTarget = { type, target };
  loadChatFeed();
}

// Bind chat navigation triggers
document.querySelectorAll('.channels-list .chat-target-btn').forEach(btn => {
  btn.onclick = () => {
    selectChatTargetLocal(btn.dataset.type, btn.dataset.target);
  };
});

// --- RENDER NOTIFICATIONS ---
async function loadNotificationsFeed() {
  try {
    const res = await apiFetch(`/api/notifications?workspace_id=${state.activeWorkspace.id}`);
    if (res.success && res.data) {
      const dropdown = document.getElementById('notifications-dropdown');
      const list = document.getElementById('notifications-list');
      const badge = document.getElementById('notification-badge');

      const unreadCount = res.data.filter(n => !n.read).length;
      if (unreadCount > 0) {
        badge.classList.remove('hidden');
      } else {
        badge.classList.add('hidden');
      }

      if (res.data.length === 0) {
        list.innerHTML = '<span class="text-xs text-muted-foreground p-3 block text-center">No alerts.</span>';
        return;
      }

      list.innerHTML = res.data.map(n => `
        <div class="notification-item ${!n.read ? 'notification-unread' : ''}" onclick="markNotificationReadLocal('${n.id}', event)">
          <h5>${n.title}</h5>
          <p class="text-xs mt-1 text-primary">${n.message}</p>
          <span class="text-[9px] text-muted-foreground mt-1 block">${n.created_at}</span>
        </div>
      `).join('');
    }
  } catch(e) {}
}

async function markNotificationReadLocal(id, e) {
  e.stopPropagation();
  try {
    await apiFetch(`/api/notifications/${id}`, { method: 'PATCH' });
    loadNotificationsFeed();
  } catch(e) {}
}

// --- ADMIN AUDIT SECURITY LOGS ---
async function loadSecurityAuditLogs() {
  try {
    const res = await apiFetch(`/api/workspace/${state.activeWorkspace.id}/audit-logs`);
    if (res.success && res.data) {
      const tbody = document.getElementById('settings-audit-table-body');
      tbody.innerHTML = res.data.map(l => `
        <tr>
          <td><span class="text-xs text-muted-foreground">${l.created_at}</span></td>
          <td><strong>${l.user_name}</strong></td>
          <td>${l.description}</td>
          <td><span class="badge ${l.action_type === 'CREATE' ? 'badge-low' : l.action_type === 'MOVE' ? 'badge-medium' : 'badge-high'}">${l.action_type}</span></td>
        </tr>
      `).join('');
    }
  } catch (err) {
    // If not OWNER or ADMIN, hide the audit logs container entirely or show access restriction
    document.getElementById('settings-audit-table-body').innerHTML = 
      '<tr><td colspan="4" class="text-center text-xs text-muted-foreground p-3">Access Denied: Only Workspace Owners or Administrators can review audit logs.</td></tr>';
  }
}

// --- LOAD WORKSPACE MEMBERS CACHE ---
async function loadWorkspaceMembers() {
  try {
    const res = await apiFetch(`/api/workspace/${state.activeWorkspace.id}/members`);
    if (res.success && res.data) {
      state.members = res.data;
      
      // Render members table in settings view
      const tbody = document.getElementById('settings-members-table-body');
      if (tbody) {
        tbody.innerHTML = res.data.map(m => `
          <tr>
            <td>
              <div class="flex items-center gap-2">
                <img src="${m.avatar_url || 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150'}" class="w-6 h-6 rounded-full" alt="Avatar">
                <span>${m.name}</span>
              </div>
            </td>
            <td>${m.email}</td>
            <td>${m.department || 'N/A'}</td>
            <td><span class="font-semibold text-primary">${m.role}</span></td>
            <td>
              ${m.role !== 'OWNER' ? `<button onclick="removeWorkspaceMemberLocal('${m.user_id}')" class="btn btn-text text-rose-500 text-xs">Remove</button>` : '<span class="text-xs text-muted-foreground">None</span>'}
            </td>
          </tr>
        `).join('');
      }
    }
  } catch(e) {}
}

async function removeWorkspaceMemberLocal(userId) {
  if (!confirm('Are you sure you want to remove this member from the workspace?')) return;
  try {
    const res = await apiFetch(`/api/workspace/${state.activeWorkspace.id}/members/${userId}`, { method: 'DELETE' });
    if (res.success) {
      loadWorkspaceMembers();
    }
  } catch(err) {
    alert(err.message);
  }
}

// --- GLOBAL SEARCH PALETTE CONTROLS ---
function toggleSearchPalette() {
  const modal = document.getElementById('modal-search');
  modal.classList.toggle('hidden-modal');
  if (!modal.classList.contains('hidden-modal')) {
    const input = document.getElementById('global-search-input');
    input.value = '';
    input.focus();
    filterSearchResults('');
  }
}

async function filterSearchResults(query) {
  const resultsBox = document.getElementById('global-search-results');
  resultsBox.innerHTML = '';
  
  if (query.trim().length === 0) {
    resultsBox.innerHTML = '<span class="text-xs text-muted-foreground block p-3 text-center">Type something to search workspace...</span>';
    return;
  }

  const queryLower = query.toLowerCase();
  
  // Search items in cached state
  const matches = [];

  // 1. Projects search
  state.projects.forEach(p => {
    if (p.name.toLowerCase().includes(queryLower) || (p.description && p.description.toLowerCase().includes(queryLower))) {
      matches.push({ title: p.name, type: 'Project', action: () => openProjectDetails(p.id) });
    }
  });

  // 2. Search tasks inside loaded projects
  // We query API for loaded tasks in details, or search globally
  state.tasks.forEach(t => {
    if (t.title.toLowerCase().includes(queryLower) || (t.description && t.description.toLowerCase().includes(queryLower))) {
      matches.push({ title: t.title, type: 'Task', action: () => {
        document.getElementById('modal-search').classList.add('hidden-modal');
        openTaskDetailsModal(t.id);
      }});
    }
  });

  if (matches.length === 0) {
    resultsBox.innerHTML = '<span class="text-xs text-muted-foreground block p-3 text-center">No search results found.</span>';
    return;
  }

  resultsBox.innerHTML = matches.map((m, idx) => `
    <div class="search-result-item" id="search-result-item-${idx}">
      <span class="search-result-title">${m.title}</span>
      <span class="search-result-type">${m.type}</span>
    </div>
  `).join('');

  // Bind click handlers
  matches.forEach((m, idx) => {
    document.getElementById(`search-result-item-${idx}`).onclick = () => {
      document.getElementById('modal-search').classList.add('hidden-modal');
      m.action();
    };
  });
}

// --- AI COPILOT CHAT MESSENGER APPEND ---
function appendCopilotMessage(content, type) {
  const box = document.getElementById('copilot-chat-box');
  const msgId = 'copilot-msg-' + Math.random().toString(36).substring(2, 9);
  
  box.innerHTML += `
    <div class="copilot-message ${type}-message" id="${msgId}">
      <p>${content}</p>
    </div>
  `;
  
  // Scroll to bottom
  box.scrollTop = box.scrollHeight;
  return msgId;
}

// --- HELPER FORMATTING FUNCTIONS ---
function showNotification(title, message, type) {
  alert(`${title}: ${message}`);
}

function formatMarkdown(text) {
  // Very simplified markdown formatting stub for browser wiki pages
  return text
    .replace(/^# (.*$)/gim, '<h2 class="text-xl font-bold mt-4">$1</h2>')
    .replace(/^## (.*$)/gim, '<h3 class="text-lg font-semibold mt-3">$1</h3>')
    .replace(/^### (.*$)/gim, '<h4 class="text-md font-semibold mt-2">$1</h4>')
    .replace(/^\- (.*$)/gim, '<li class="ml-4 list-disc">$1</li>')
    .replace(/`(.*?)`/gim, '<code class="bg-slate-900 px-1 rounded">$1</code>')
    .replace(/\n/gim, '<br>');
}

function roundHours(minutes) {
  return (minutes / 60).toFixed(1);
}
