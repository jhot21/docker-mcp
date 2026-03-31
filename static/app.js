// static/app.js

// --- Tab switching ---
document.querySelectorAll('.tabs').forEach(tabGroup => {
  tabGroup.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.tab;
      const parent = btn.closest('section') || document;

      tabGroup.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      parent.querySelectorAll('.tab-pane').forEach(pane => {
        pane.classList.toggle('active', pane.dataset.tab === target);
      });
    });
  });
  // Activate first tab
  tabGroup.querySelector('.tab-btn')?.click();
});

// --- Copy buttons ---
document.querySelectorAll('pre').forEach(pre => {
  const btn = document.createElement('button');
  btn.className = 'copy-btn';
  btn.textContent = 'copy';
  btn.addEventListener('click', () => {
    navigator.clipboard.writeText(pre.querySelector('code')?.textContent ?? pre.textContent);
    btn.textContent = 'copied!';
    setTimeout(() => btn.textContent = 'copy', 1500);
  });
  pre.style.position = 'relative';
  pre.appendChild(btn);
});

// --- Tool reference ---
async function loadTools() {
  const container = document.getElementById('tool-list');
  if (!container) return;

  try {
    const res = await fetch('/api/tools');
    const tools = await res.json();

    tools.forEach(tool => {
      const div = document.createElement('div');
      div.className = 'tool';

      const params = Object.entries(tool.parameters || {}).map(([name, p]) => {
        const reqBadge = p.required ? '<span class="required">required</span>' : `<span class="default">default: ${JSON.stringify(p.default)}</span>`;
        return `<div class="param"><code>${name}</code><span class="type">${p.type}</span>${reqBadge}</div>`;
      }).join('');

      const readOnly = tool.annotations?.readOnlyHint
        ? '<span class="badge">read-only</span>' : '';

      div.innerHTML = `
        <div class="tool-header">
          <span class="tool-name">${tool.name}</span>
          ${readOnly}
          <span class="tool-desc">${tool.description}</span>
        </div>
        <div class="tool-params">${params || '<em>No parameters</em>'}</div>
      `;
      div.querySelector('.tool-header').addEventListener('click', () => div.classList.toggle('open'));
      container.appendChild(div);
    });
  } catch (e) {
    container.innerHTML = '<p>Failed to load tools. Is the server running?</p>';
  }
}

loadTools();
