/* Quest App frontend */

const S = {
  data: null,
  view: 'board',
  dragId: null,
  timer: { id: null, startedAt: null, accumulated: 0, handle: null },
};

const $ = (sel, root = document) => root.querySelector(sel);

function esc(str) {
  return String(str ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]));
}

function fmtTime(sec) {
  sec = Math.max(0, Math.floor(sec));
  if (sec < 60) return `${sec} s`;
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  if (h) return `${h}:${String(m).padStart(2, '0')} h`;
  return `${m} min`;
}

function fmtClock(sec) {
  sec = Math.max(0, Math.floor(sec));
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = sec % 60;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

async function api(path, body) {
  const opts = body === undefined
    ? {}
    : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

let toastHandle;
function toast(msg) {
  const el = $('#toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastHandle);
  toastHandle = setTimeout(() => el.classList.remove('show'), 2200);
}

/* ---------------- quest helpers ---------------- */

function questColor(name) {
  if (!name) return '#4b5563';
  const q = (S.data.quests || []).find((x) => x.name.toLowerCase() === name.toLowerCase());
  return q ? q.color : '#4b5563';
}

function nextDay(offset = 1) {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return d.toISOString().slice(0, 10);
}

/* ---------------- loading ---------------- */

async function load() {
  S.data = await api('/api/state');
  $('#vaultlabel').textContent = `${S.data.tasks.length} Tasks`;
  render();
}

/* ---------------- rendering ---------------- */

function render() {
  renderBoard();
  renderFocus();
  renderDone();
  renderStats();
}

function cardEl(task) {
  const el = document.createElement('div');
  el.className = 'card';
  el.draggable = true;
  el.dataset.id = task.id;
  el.style.setProperty('--quest', questColor(task.quest));
  el.innerHTML = `
    <button class="menu-btn" title="Optionen">⋯</button>
    <div class="text${task.done ? ' strike' : ''}">${esc(task.text)}</div>
    <div class="meta">
      <span class="check" title="Erledigt"></span>
      <span class="chip">${esc(task.quest || 'ohne Quest')}</span>
      ${task.seconds ? `<span>${fmtTime(task.seconds)}</span>` : ''}
    </div>`;

  el.querySelector('.menu-btn').addEventListener('click', (ev) => openMenu(ev, task));
  el.querySelector('.check').addEventListener('click', async (ev) => {
    ev.stopPropagation();
    try {
      await api('/api/task/toggle', { id: task.id });
      toast('Erledigt');
      await load();
    } catch (err) { toast(err.message); }
  });

  el.addEventListener('dragstart', (ev) => {
    S.dragId = task.id;
    el.classList.add('dragging');
    ev.dataTransfer.effectAllowed = 'move';
    ev.dataTransfer.setData('text/plain', task.id);
  });
  el.addEventListener('dragend', () => {
    S.dragId = null;
    el.classList.remove('dragging');
  });
  el.addEventListener('dblclick', () => {
    switchView('focus');
    const f = S.data.tasks.find((t) => t.id === task.id);
    if (f) S.timer.id = f.id;
    renderFocus();
  });
  return el;
}

function renderBoard() {
  const board = $('#board');
  board.innerHTML = '';
  if (!S.data) return;

  const open = S.data.tasks.filter((t) => !t.done);

  for (const col of S.data.columns) {
    const tasks = open
      .filter((t) => (t.day || null) === col.day)
      .sort((a, b) => a.order - b.order);

    const column = document.createElement('div');
    column.className = 'column' + (col.day === S.data.today ? ' today' : '');
    column.dataset.day = col.day || '';

    const head = document.createElement('div');
    head.className = 'column-head';
    head.innerHTML = `<span>${esc(col.label)}</span><span class="count">${tasks.length}</span>`;
    column.appendChild(head);

    const body = document.createElement('div');
    body.className = 'column-body';
    tasks.forEach((t) => body.appendChild(cardEl(t)));
    column.appendChild(body);

    const allow = (ev) => {
      ev.preventDefault();
      ev.dataTransfer.dropEffect = 'move';
      column.classList.add('over');
    };
    body.addEventListener('dragover', allow);
    column.addEventListener('dragleave', (ev) => {
      if (!column.contains(ev.relatedTarget)) column.classList.remove('over');
    });

    body.addEventListener('drop', async (ev) => {
      ev.preventDefault();
      column.classList.remove('over');
      const id = S.dragId || ev.dataTransfer.getData('text/plain');
      if (!id) return;
      const under = document.elementFromPoint(ev.clientX, ev.clientY);
      const cardUnder = under && under.closest('.card');
      const before = cardUnder && cardUnder.dataset.id !== id ? cardUnder.dataset.id : null;
      try {
        await api('/api/task/move', { id, day: col.day, before });
        await load();
      } catch (err) { toast(err.message); }
    });

    board.appendChild(column);
  }
}

function renderFocus() {
  const wrap = $('#focus');
  if (!S.data) return;

  const today = S.data.today;
  const todays = S.data.tasks
    .filter((t) => t.day === today && !t.done)
    .sort((a, b) => a.order - b.order);

  if (!todays.length) {
    wrap.innerHTML = `
      <div class="focus-card">
        <h1>Nichts geplant für heute</h1>
        <p class="muted">Zieh ein paar Tasks auf die Spalte „Heute“ — dann starten wir.</p>
        <div class="focus-actions"><button class="primary" id="to-board">Zum Board</button></div>
      </div>`;
    $('#to-board', wrap).addEventListener('click', () => switchView('board'));
    stopTimer(false);
    return;
  }

  const selected = todays.find((t) => t.id === S.timer.id) || todays[0];
  if (S.timer.id !== selected.id) stopTimer(false), (S.timer.id = selected.id);
  activateTimerTask(selected);

  const seconds = selected.seconds + S.timer.accumulated + (S.timer.startedAt ? (Date.now() - S.timer.startedAt) / 1000 : 0);

  wrap.innerHTML = `
    <div class="focus-card" style="--quest:${questColor(selected.quest)}">
      <div class="meta">
        <span class="chip">${esc(selected.quest || 'ohne Quest')}</span>
        <span class="muted">${esc(selected.file)}:${selected.line}</span>
      </div>
      <h1>${esc(selected.text)}</h1>
      <div class="timer${S.timer.startedAt ? ' running' : ''}" id="clock">${fmtClock(seconds)}</div>
      <div class="focus-actions">
        <button class="${S.timer.startedAt ? 'ghost' : 'primary'}" id="toggle-timer">${S.timer.startedAt ? '⏸ Pause' : '▶ Start'}</button>
        <button class="done" id="complete">✓ Fertig</button>
        <button class="ghost" id="later">Später</button>
      </div>
      <textarea class="notes" id="notes" placeholder="Notizen zu dieser Aufgabe …">${esc(selected.notes)}</textarea>
      <div class="focus-side">
        <span>${todays.length} offen heute</span>
        <span>·</span>
        <label>Verschieben:
          <select id="move-select">
            <option value="">—</option>
            ${S.data.columns.filter((c) => c.day).map((c) => `<option value="${c.day}">${esc(c.label)}</option>`).join('')}
          </select>
        </label>
      </div>
    </div>`;

  $('#toggle-timer', wrap).addEventListener('click', toggleTimer);
  $('#complete', wrap).addEventListener('click', () => completeTask(selected));
  $('#later', wrap).addEventListener('click', async () => {
    await pauseTimer();
    await api('/api/task/move', { id: selected.id, day: nextDay(1) });
    S.timer.id = null;
    await load();
    toast('Auf morgen verschoben');
  });
  $('#move-select', wrap).addEventListener('change', async (ev) => {
    if (!ev.target.value) return;
    await pauseTimer();
    await api('/api/task/move', { id: selected.id, day: ev.target.value });
    S.timer.id = null;
    await load();
    toast('Verschoben');
  });

  const notes = $('#notes', wrap);
  let noteTimer;
  notes.addEventListener('input', () => {
    clearTimeout(noteTimer);
    noteTimer = setTimeout(() => {
      api('/api/task/notes', { id: selected.id, notes: notes.value }).catch(() => {});
    }, 700);
  });

  if (!S.timer.handle) {
    S.timer.handle = setInterval(() => {
      const clock = $('#clock');
      if (!clock || !S.timer.startedAt) return;
      const live = (Date.now() - S.timer.startedAt) / 1000;
      const base = (S.timer.baseSeconds || 0) + S.timer.accumulated + live;
      clock.textContent = fmtClock(base);
    }, 250);
  }
}

function activateTimerTask(task) {
  S.timer.baseSeconds = task.seconds;
}

async function toggleTimer() {
  if (S.timer.startedAt) {
    await pauseTimer();
  } else {
    S.timer.startedAt = Date.now();
  }
  renderFocus();
}

async function pauseTimer() {
  if (!S.timer.startedAt || !S.timer.id) return;
  const elapsed = Math.round((Date.now() - S.timer.startedAt) / 1000);
  S.timer.startedAt = null;
  if (elapsed > 0) {
    S.timer.accumulated += elapsed;
    try {
      await api('/api/task/time', { id: S.timer.id, seconds: elapsed });
    } catch (err) { toast(err.message); }
  }
}

function stopTimer(doRender = true) {
  if (S.timer.startedAt) {
    pauseTimer().then(() => { if (doRender) renderFocus(); });
  }
  S.timer.id = null;
  S.timer.accumulated = 0;
  S.timer.startedAt = null;
}

async function completeTask(task) {
  try {
    await pauseTimer();
    await api('/api/task/toggle', { id: task.id, done: true });
    S.timer.id = null;
    S.timer.accumulated = 0;
    await load();
    toast('Erledigt ✨');
  } catch (err) { toast(err.message); }
}

function renderDone() {
  const wrap = $('#done');
  if (!S.data) return;
  const done = S.data.tasks.filter((t) => t.done);
  if (!done.length) {
    wrap.innerHTML = '<p class="empty">Noch nichts erledigt. Der Berg kommt noch.</p>';
    return;
  }
  const groups = {};
  done.forEach((t) => {
    const key = t.day || 'ohne Tag';
    (groups[key] = groups[key] || []).push(t);
  });
  const keys = Object.keys(groups).sort().reverse();
  wrap.innerHTML = keys.map((k) => `
    <div class="done-day">
      <h3>${esc(k)}</h3>
      ${groups[k].map((t) => `
        <div class="done-item" data-id="${t.id}">
          <button class="undo" title="Wieder öffnen">↺</button>
          <span>${esc(t.text)}</span>
          <span class="chip" style="--quest:${questColor(t.quest)}">${esc(t.quest || 'ohne Quest')}</span>
          <span class="t">${t.seconds ? fmtTime(t.seconds) : ''}</span>
        </div>`).join('')}
    </div>`).join('');

  wrap.querySelectorAll('.undo').forEach((btn) => {
    btn.addEventListener('click', async (ev) => {
      ev.stopPropagation();
      const id = btn.closest('.done-item').dataset.id;
      try {
        await api('/api/task/toggle', { id, done: false });
        await load();
      } catch (err) { toast(err.message); }
    });
  });
}

function renderStats() {
  const wrap = $('#stats');
  if (!S.data) return;
  const stats = S.data.stats;
  const quests = S.data.quests;
  const entries = Object.entries(stats.per_quest).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, v]) => v));

  wrap.innerHTML = `
    <div class="stat-head">Woche ab ${stats.week_start}</div>
    <div class="stat-sub">Input gemessen in Zeit — ${fmtTime(stats.total)} insgesamt in Quest-Arbeit</div>
    ${entries.length ? entries.map(([name, sec]) => {
      const q = quests.find((x) => x.name.toLowerCase() === name.toLowerCase());
      const target = q && q.target_hours ? q.target_hours * 3600 : null;
      const pct = Math.round((sec / (target || max)) * 100);
      return `
        <div class="bar-row">
          <div class="bar-label">${esc(name)}</div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, pct)}%;background:${questColor(name)}"></div></div>
          <div class="bar-val">${fmtTime(sec)}${target ? ` / ${q.target_hours} h` : ''}</div>
        </div>`;
    }).join('') : '<p class="empty">Noch keine Zeit erfasst. Starte den Timer im Fokus.</p>'}
    <p class="stat-sub" style="margin-top:26px">Quests: ${quests.map((q) => `<span class="chip" style="--quest:${q.color};margin-right:6px">${esc(q.name)}</span>`).join('') || '—'}</p>`;
}

/* ---------------- card menu ---------------- */

function closeMenu() {
  document.querySelectorAll('.menu').forEach((m) => m.remove());
}

function openMenu(ev, task) {
  ev.stopPropagation();
  closeMenu();
  const menu = document.createElement('div');
  menu.className = 'menu';

  const questTitle = document.createElement('div');
  questTitle.className = 'menu-title';
  questTitle.textContent = 'Quest';
  menu.appendChild(questTitle);

  const none = document.createElement('button');
  none.innerHTML = '<span class="swatch" style="background:#4b5563"></span>ohne Quest';
  none.addEventListener('click', () => assignQuest(task, null));
  menu.appendChild(none);

  S.data.quests.forEach((q) => {
    const b = document.createElement('button');
    b.innerHTML = `<span class="swatch" style="background:${q.color}"></span>${esc(q.name)}`;
    b.addEventListener('click', () => assignQuest(task, q.name));
    menu.appendChild(b);
  });

  const dayTitle = document.createElement('div');
  dayTitle.className = 'menu-title';
  dayTitle.textContent = 'Tag';
  menu.appendChild(dayTitle);

  S.data.columns.forEach((c) => {
    const b = document.createElement('button');
    b.textContent = c.label;
    b.addEventListener('click', async () => {
      closeMenu();
      await api('/api/task/move', { id: task.id, day: c.day });
      await load();
    });
    menu.appendChild(b);
  });

  document.body.appendChild(menu);
  const rect = ev.currentTarget.getBoundingClientRect();
  const top = Math.min(rect.bottom + 6, window.innerHeight - menu.offsetHeight - 10);
  const left = Math.min(rect.left, window.innerWidth - menu.offsetWidth - 10);
  menu.style.top = `${top}px`;
  menu.style.left = `${left}px`;
}

async function assignQuest(task, quest) {
  closeMenu();
  try {
    await api('/api/task/quest', { id: task.id, quest });
    await load();
  } catch (err) { toast(err.message); }
}

document.addEventListener('click', closeMenu);

/* ---------------- views ---------------- */

function switchView(name) {
  if (S.view === 'focus' && name !== 'focus') pauseTimer();
  S.view = name;
  document.querySelectorAll('.tabs button').forEach((b) => {
    b.classList.toggle('active', b.dataset.view === name);
  });
  document.querySelectorAll('.view').forEach((v) => {
    v.classList.toggle('active', v.id === `view-${name}`);
  });
  // refresh from server so time/done/stats are current
  load().catch((err) => toast(err.message));
}

document.querySelectorAll('.tabs button').forEach((btn) => {
  btn.addEventListener('click', () => switchView(btn.dataset.view));
});

$('#rescan').addEventListener('click', async () => {
  try {
    await api('/api/scan', {});
    await load();
    toast('Vault neu eingelesen');
  } catch (err) { toast(err.message); }
});

document.addEventListener('keydown', (ev) => {
  if (ev.key === ' ' && S.view === 'focus' && !['TEXTAREA', 'INPUT', 'SELECT'].includes(document.activeElement.tagName)) {
    ev.preventDefault();
    toggleTimer();
  }
});

load().catch((err) => {
  document.body.innerHTML = `<p style="padding:30px;color:#f87171">Fehler: ${esc(err.message)}</p>`;
});
