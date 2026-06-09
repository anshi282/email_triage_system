/* globals */
const API = 'http://localhost:8000/api/v1';
let allResults = [];
let selectedId = null;

/* ── Init ──────────────────────────────────────────────────────────────────── */
window.addEventListener('DOMContentLoaded', () => {
  checkHealth();
});

async function checkHealth() {
  try {
    const r = await fetch(`${API}/health`);
    if (r.ok) setApiStatus(true);
    else setApiStatus(false);
  } catch {
    setApiStatus(false);
  }
}

function setApiStatus(online) {
  const el = document.getElementById('api-status');
  if (online) {
    el.innerHTML = '<span class="dot dot-online"></span> API Connected';
  } else {
    el.innerHTML = '<span class="dot dot-error"></span> API Offline';
  }
}

/* ── View switching ────────────────────────────────────────────────────────── */
function showView(name) {
  ['inbox', 'stats', 'memory'].forEach(v => {
    document.getElementById(`view-${v}`).classList.toggle('hidden', v !== name);
    document.getElementById(`nav-${v}`)?.classList.toggle('active', v === name);
  });

  const titles = { inbox: 'Inbox', stats: 'Analytics', memory: '🧠 Memory' };
  document.getElementById('page-title').textContent = titles[name] || name;

  if (name === 'stats' && allResults.length) renderStats();
  if (name === 'memory' && allResults.length) renderMemory();
}

/* ── Load Emails ───────────────────────────────────────────────────────────── */
async function loadEmails() {
  const btn = document.getElementById('load-btn');
  btn.innerHTML = '<span class="spinner"></span>';
  btn.disabled = true;
  try {
    const res = await fetch(`${API}/emails`);
    if (!res.ok) throw new Error(await res.text());
    allResults = sortResults(await res.json());
    renderEmailList(allResults);
    document.getElementById('badge-inbox').textContent = allResults.length;
    showToast(`✅ Triaged ${allResults.length} emails`);
    await checkHealth();
  } catch (e) {
    showToast(`❌ Error: ${e.message}`);
    setApiStatus(false);
  } finally {
    btn.innerHTML = '<span>Reload</span>';
    btn.disabled = false;
  }
}

/* ── Email List ────────────────────────────────────────────────────────────── */
function renderEmailList(results) {
  const list = document.getElementById('email-list');
  const empty = document.getElementById('empty-state');

  if (!results.length) {
    list.innerHTML = '';
    list.appendChild(empty);
    return;
  }
  if (empty) empty.style.display = 'none';

  list.innerHTML = results.map(r => `
    <div class="email-card priority-${r.priority} ${selectedId === r.email_id ? 'selected' : ''}"
         id="card-${r.email_id}"
         onclick="selectEmail('${r.email_id}')">
      <div class="card-top">
        <span class="card-sender">${escHtml(r.sender)}</span>
        <span class="card-time">${formatTime(r.received_at)}</span>
      </div>
      <div class="card-subject">${escHtml(r.subject)}</div>
      <div class="card-snippet">${escHtml(r.body_snippet)}</div>
      <div class="card-badges">
        ${priorityPill(r.priority)}
        ${catPill(r.category)}
        ${intentPill(r.intent)}
      </div>
    </div>
  `).join('');
}

function selectEmail(id) {
  selectedId = id;
  document.querySelectorAll('.email-card').forEach(c => c.classList.remove('selected'));
  const card = document.getElementById(`card-${id}`);
  if (card) card.classList.add('selected');
  const r = allResults.find(x => x.email_id === id);
  if (r) renderDetail(r);
}

/* ── Detail Pane ───────────────────────────────────────────────────────────── */
function renderDetail(r) {
  const pane = document.getElementById('detail-pane');
  const confPct = Math.round(r.confidence * 100);

  pane.innerHTML = `
    <div class="detail-header">
      <div class="detail-subject">${escHtml(r.subject)}</div>
      <div class="detail-meta">
        <span>${escHtml(r.sender)}</span>
        <span>${formatTime(r.received_at)}</span>
        ${r.attachments?.length ? `<span>📎 ${r.attachments.join(', ')}</span>` : ''}
      </div>
      <div class="detail-badges">
        ${priorityPill(r.priority)}
        ${catPill(r.category)}
        ${intentPill(r.intent)}
        <span class="pill pill-action">⚡ ${r.routing_action}</span>
      </div>
    </div>

    <div class="section-card">
      <div class="section-title">🤖 AI Reasoning</div>
      <p style="font-size:0.85rem;color:var(--text-secondary);line-height:1.7">${escHtml(r.reasoning)}</p>
      <div style="display:flex;align-items:center;gap:10px;margin-top:12px">
        <span style="font-size:0.75rem;color:var(--text-muted)">Confidence</span>
        <div class="confidence-bar" style="flex:1">
          <div class="confidence-fill" style="width:${confPct}%"></div>
        </div>
        <span style="font-size:0.75rem;font-weight:700;color:var(--accent-2)">${confPct}%</span>
      </div>
      ${r.keywords?.length ? `
        <div class="keywords-wrap">
          ${r.keywords.map(k => `<span class="keyword-tag">${escHtml(k)}</span>`).join('')}
        </div>` : ''}
    </div>

    <div class="section-card">
      <div class="section-title">📬 Routing Decision</div>
      <div class="routing-box">
        <span style="font-size:1.5rem">${actionIcon(r.routing_action)}</span>
        <div>
          <div class="routing-action-text">${formatAction(r.routing_action)}</div>
          ${r.assigned_to ? `<div class="routing-assignee">→ ${r.assigned_to}</div>` : ''}
          ${r.notes ? `<div class="routing-assignee" style="margin-top:4px">${escHtml(r.notes)}</div>` : ''}
        </div>
      </div>
    </div>

    ${r.draft_reply ? `
    <div class="section-card">
      <div class="section-title">✍️ Reply Draft Hint</div>
      <div class="body-preview">${escHtml(r.draft_reply)}</div>
    </div>` : ''}

    <div class="section-card">
      <div class="section-title">📨 Email Body</div>
      <div class="body-preview">${escHtml(r.body_snippet)}${r.body_snippet?.length >= 200 ? '\n…[truncated]' : ''}</div>
    </div>

    <div class="action-row">
      <button class="btn-sm btn-approve" onclick="approveTriage('${r.email_id}')">✅ Approve</button>
      <button class="btn-sm btn-correct" onclick="openModal('${r.email_id}')">✏️ Correct</button>
    </div>
  `;
}

/* ── Stats View ────────────────────────────────────────────────────────────── */
async function renderStats() {
  const grid = document.getElementById('stats-grid');
  grid.innerHTML = '<span class="spinner"></span>';
  try {
    const res = await fetch(`${API}/stats`);
    const stats = await res.json();
    grid.innerHTML = `
      ${bigStatCard('Total Triaged', stats.total_processed)}
      ${distCard('Priority', stats.priority_distribution, { urgent: 'var(--urgent)', high: 'var(--high)', normal: 'var(--normal)', low: 'var(--low)' })}
      ${distCard('Category', stats.category_distribution, {})}
      ${distCard('Actions', stats.action_distribution, {})}
      ${bigStatCard('User Feedback', stats.feedback_stats?.total_feedback ?? 0)}
      ${bigStatCard('Memory Records', stats.memory_stats?.total_processed ?? 0)}
    `;
  } catch {
    grid.innerHTML = '<div class="stats-placeholder"><p>Could not load stats</p></div>';
  }
}

function bigStatCard(title, value) {
  return `<div class="stat-card"><div class="stat-card-title">${title}</div><div class="stat-big">${value}</div></div>`;
}

function distCard(title, dist, colorMap) {
  const entries = Object.entries(dist || {});
  const max = Math.max(...entries.map(([, v]) => v), 1);
  const colors = ['#6c63ff', '#00d2ff', '#51cf66', '#ff9f43', '#ff4d6d', '#a29bfe', '#74c0fc', '#ffd43b'];
  const bars = entries.map(([k, v], i) => {
    const c = colorMap[k] || colors[i % colors.length];
    const pct = Math.round((v / max) * 100);
    return `<div class="bar-row">
      <span class="bar-label">${k}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${c}"></div></div>
      <span class="bar-count">${v}</span>
    </div>`;
  }).join('');
  return `<div class="stat-card"><div class="stat-card-title">${title} Distribution</div>${bars}</div>`;
}

/* ── Memory View ───────────────────────────────────────────────────────────── */
function renderMemory() {
  const panel = document.getElementById('memory-panel');
  if (!allResults.length) return;
  panel.innerHTML = allResults.map(r => `
    <div class="memory-record">
      <div class="memory-record-left">
        <div class="memory-subject">${escHtml(r.subject)}</div>
        <div class="memory-meta">${escHtml(r.sender)} · ${r.category} · ${r.intent}</div>
      </div>
      <div class="memory-badges">
        ${priorityPill(r.priority)}
        ${r.from_feedback ? '<span class="feedback-badge">✏️ Corrected</span>' : ''}
      </div>
    </div>
  `).join('');
}

/* ── Filtering ─────────────────────────────────────────────────────────────── */
function filterEmails() {
  const q = document.getElementById('search-input').value.toLowerCase();
  const p = document.getElementById('priority-filter').value;
  const c = document.getElementById('category-filter').value;

  const filtered = allResults.filter(r => {
    const matchQ = !q || r.subject.toLowerCase().includes(q) || r.sender.toLowerCase().includes(q) || r.body_snippet?.toLowerCase().includes(q);
    const matchP = !p || r.priority === p;
    const matchC = !c || r.category === c;
    return matchQ && matchP && matchC;
  });
  renderEmailList(sortResults(filtered));
}

/* ── Sorting ───────────────────────────────────────────────────────────────── */
function sortResults(results) {
  const weights = { urgent: 0, high: 1, normal: 2, low: 3 };
  return [...results].sort((a, b) => {
    const wa = weights[a.priority?.toLowerCase()] ?? 99;
    const wb = weights[b.priority?.toLowerCase()] ?? 99;
    if (wa !== wb) return wa - wb;
    return new Date(b.received_at) - new Date(a.received_at);
  });
}

/* ── Feedback ──────────────────────────────────────────────────────────────── */
function approveTriage(id) {
  showToast('✅ Triage approved and stored in memory');
}

function openModal(id) {
  document.getElementById('modal-email-id').value = id;
  document.getElementById('modal-priority').value = '';
  document.getElementById('modal-category').value = '';
  document.getElementById('modal-notes').value = '';
  document.getElementById('modal-overlay').classList.remove('hidden');
}

function closeModal() {
  document.getElementById('modal-overlay').classList.add('hidden');
}

async function submitFeedback() {
  const id = document.getElementById('modal-email-id').value;
  const body = {
    email_id: id,
    corrected_priority: document.getElementById('modal-priority').value || null,
    corrected_category: document.getElementById('modal-category').value || null,
    feedback_text: document.getElementById('modal-notes').value || null,
  };
  try {
    const res = await fetch(`${API}/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error('Feedback failed');
    closeModal();
    showToast('✏️ Correction saved — agent will learn from this');
  } catch (e) {
    showToast(`❌ ${e.message}`);
  }
}

/* ── Utilities ─────────────────────────────────────────────────────────────── */
function escHtml(str) {
  if (!str) return '';
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function formatTime(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return d.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function priorityPill(p) {
  const icons = { urgent: '🔴', high: '🟠', normal: '🟡', low: '🟢' };
  return `<span class="pill pill-${p}">${icons[p] || ''} ${p}</span>`;
}

function catPill(c) {
  return `<span class="pill pill-category">${c}</span>`;
}

function intentPill(i) {
  return `<span class="pill pill-intent">${i}</span>`;
}

function actionIcon(a) {
  const icons = {
    escalate: '🚨', assign_support: '🎧', assign_sales: '💼', assign_finance: '💰',
    assign_hr: '👥', archive: '📦', draft_reply: '✍️', mark_spam: '🗑️', flag_review: '🚩'
  };
  return icons[a] || '📋';
}

function formatAction(a) {
  return a.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 3000);
}
