const API = '';
let currentProfile = null;

// Tab navigation
document.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById('tab-' + tab.dataset.tab).classList.add('active');
    });
});

// Fetch helpers
async function api(path, options = {}) {
    const res = await fetch(API + path, {
        headers: { 'Content-Type': 'application/json' },
        ...options,
    });
    return res.json();
}

// Status
async function loadStatus() {
    const data = await api('/api/status');
    document.getElementById('status-dot').className = 'dot ' + (data.enabled ? 'active' : '');
    document.getElementById('status-text').textContent = data.enabled ? '已启用' : '已禁用';
    document.getElementById('active-profile').textContent = '配置: ' + data.active_profile;
}

// Profiles
async function loadProfiles() {
    const data = await api('/api/profiles');
    const list = document.getElementById('profiles-list');
    list.innerHTML = data.profiles.map(p => `
        <div class="card ${p.active ? 'active' : ''}" data-name="${p.name}">
            <div class="card-info">
                <h4>${p.name} ${p.active ? '(当前)' : ''}</h4>
                <p>${p.description || '无描述'} | ${p.button_count} 个映射 | ${p.app_count} 个应用规则</p>
            </div>
            <div class="card-actions">
                ${!p.active ? `<button class="btn-secondary" onclick="activateProfile('${p.name}')">激活</button>` : ''}
                <button class="btn-secondary" onclick="editProfile('${p.name}')">编辑</button>
                ${p.name !== 'Default' ? `<button class="btn-danger" onclick="deleteProfile('${p.name}')">删除</button>` : ''}
            </div>
        </div>
    `).join('');
}

async function activateProfile(name) {
    await api(`/api/profiles/${name}/activate`, { method: 'POST' });
    loadProfiles();
    loadStatus();
}

async function editProfile(name) {
    const data = await api(`/api/profiles/${name}`);
    currentProfile = data;
    loadButtonMappings(data);
    loadGestureConfig(data);
    loadSettings(data);
    document.querySelector('[data-tab="buttons"]').click();
}

async function deleteProfile(name) {
    if (!confirm(`确定删除配置 "${name}" ?`)) return;
    await api(`/api/profiles/${name}`, { method: 'DELETE' });
    loadProfiles();
}

document.getElementById('btn-new-profile').addEventListener('click', () => {
    const name = prompt('输入配置名称:');
    if (!name) return;
    api('/api/profiles', {
        method: 'POST',
        body: JSON.stringify({ name, description: '' }),
    }).then(() => loadProfiles());
});

// Button mappings
function loadButtonMappings(profile) {
    const container = document.getElementById('button-mappings');
    const buttons = profile.buttons || {};
    const btnNames = ['xbutton1', 'xbutton2', 'middle'];
    const btnLabels = { xbutton1: '侧键1', xbutton2: '侧键2', middle: '中键' };

    container.innerHTML = btnNames.map(btn => {
        const mapping = buttons[btn] || { action: 'key', key: '' };
        return `
            <div class="mapping-item">
                <label>${btnLabels[btn]}</label>
                <select data-btn="${btn}" data-field="action" onchange="onActionTypeChange(this)">
                    <option value="key" ${mapping.action === 'key' ? 'selected' : ''}>按键</option>
                    <option value="mouse" ${mapping.action === 'mouse' ? 'selected' : ''}>鼠标点击</option>
                    <option value="media" ${mapping.action === 'media' ? 'selected' : ''}>媒体控制</option>
                    <option value="launch" ${mapping.action === 'launch' ? 'selected' : ''}>启动程序</option>
                    <option value="disabled" ${mapping.action === 'disabled' ? 'selected' : ''}>禁用</option>
                </select>
                <input type="text" data-btn="${btn}" data-field="key"
                       value="${mapping.key || mapping.path || ''}"
                       placeholder="${getPlaceholder(mapping.action)}">
            </div>
        `;
    }).join('');
}

function getPlaceholder(action) {
    const map = { key: 'ctrl+z', mouse: 'left_click', media: 'play_pause', launch: 'C:/app.exe', disabled: '' };
    return map[action] || '';
}

function onActionTypeChange(select) {
    const btn = select.dataset.btn;
    const input = document.querySelector(`input[data-btn="${btn}"]`);
    input.placeholder = getPlaceholder(select.value);
    if (select.value === 'disabled') input.value = '';
}

// Mouse diagram click
document.querySelectorAll('.mouse-btn').forEach(el => {
    el.addEventListener('click', () => {
        const btn = el.dataset.btn;
        const input = document.querySelector(`input[data-btn="${btn}"]`);
        if (input) input.focus();
    });
});

// Gesture config
function loadGestureConfig(profile) {
    const g = profile.gestures || {};
    document.getElementById('gesture-activation-btn').value = g.activation_button || 'xbutton1';
    document.getElementById('gesture-threshold').value = g.direction_threshold || 50;
    document.getElementById('threshold-value').textContent = g.direction_threshold || 50;

    const dirs = g.directions || {};
    ['up', 'down', 'left', 'right'].forEach(dir => {
        const input = document.querySelector(`.dir-item input[data-dir="${dir}"]`);
        if (input && dirs[dir]) {
            input.value = dirs[dir].key || '';
        }
    });
}

document.getElementById('gesture-threshold').addEventListener('input', e => {
    document.getElementById('threshold-value').textContent = e.target.value;
});

// Settings
function loadSettings(profile) {
    const s = profile.sensitivity || {};
    const sc = profile.scroll || {};
    document.getElementById('sensitivity-enabled').checked = s.enabled || false;
    document.getElementById('sensitivity-multiplier').value = s.multiplier || 1.0;
    document.getElementById('sensitivity-value').textContent = (s.multiplier || 1.0) + 'x';
    document.getElementById('scroll-invert-v').checked = sc.invert_vertical || false;
    document.getElementById('scroll-invert-h').checked = sc.invert_horizontal || false;
    document.getElementById('scroll-speed').value = sc.speed_multiplier || 1.0;
    document.getElementById('scroll-speed-value').textContent = (sc.speed_multiplier || 1.0) + 'x';

    const appRules = document.getElementById('app-rules');
    const apps = profile.applications || [];
    appRules.innerHTML = apps.map((app, i) => `
        <div class="app-rule">
            <input type="text" value="${app.process || ''}" placeholder="进程名 (如 chrome.exe)">
            <button class="btn-danger" onclick="this.parentElement.remove()">删除</button>
        </div>
    `).join('');
}

document.getElementById('sensitivity-multiplier').addEventListener('input', e => {
    document.getElementById('sensitivity-value').textContent = parseFloat(e.target.value).toFixed(1) + 'x';
});
document.getElementById('scroll-speed').addEventListener('input', e => {
    document.getElementById('scroll-speed-value').textContent = parseFloat(e.target.value).toFixed(1) + 'x';
});

document.getElementById('btn-add-app').addEventListener('click', () => {
    const container = document.getElementById('app-rules');
    const div = document.createElement('div');
    div.className = 'app-rule';
    div.innerHTML = `
        <input type="text" value="" placeholder="进程名 (如 chrome.exe)">
        <button class="btn-danger" onclick="this.parentElement.remove()">删除</button>
    `;
    container.appendChild(div);
});

// Save settings
document.getElementById('btn-save-settings').addEventListener('click', async () => {
    if (!currentProfile) {
        alert('请先选择一个配置进行编辑');
        return;
    }

    // Gather button mappings
    const buttons = {};
    document.querySelectorAll('.mapping-item').forEach(item => {
        const btn = item.querySelector('select').dataset.btn;
        const action = item.querySelector('select').value;
        const key = item.querySelector('input').value;
        if (action !== 'disabled' || key) {
            buttons[btn] = { action };
            if (action === 'launch') buttons[btn].path = key;
            else if (key) buttons[btn].key = key;
        }
    });

    // Gather gestures
    const directions = {};
    ['up', 'down', 'left', 'right'].forEach(dir => {
        const input = document.querySelector(`.dir-item input[data-dir="${dir}"]`);
        if (input && input.value) {
            directions[dir] = { action: 'key', key: input.value };
        }
    });

    const gestures = {
        activation_button: document.getElementById('gesture-activation-btn').value,
        direction_threshold: parseInt(document.getElementById('gesture-threshold').value),
        directions,
        trajectories: currentProfile.gestures?.trajectories || [],
    };

    // Gather settings
    const sensitivity = {
        enabled: document.getElementById('sensitivity-enabled').checked,
        multiplier: parseFloat(document.getElementById('sensitivity-multiplier').value),
    };
    const scroll = {
        invert_vertical: document.getElementById('scroll-invert-v').checked,
        invert_horizontal: document.getElementById('scroll-invert-h').checked,
        speed_multiplier: parseFloat(document.getElementById('scroll-speed').value),
    };

    // Gather app rules
    const applications = [];
    document.querySelectorAll('.app-rule input').forEach(input => {
        if (input.value.trim()) {
            applications.push({ process: input.value.trim() });
        }
    });

    const updated = {
        profile: currentProfile.profile,
        buttons,
        gestures,
        sensitivity,
        scroll,
        applications,
    };

    await api(`/api/profiles/${currentProfile.profile.name}`, {
        method: 'PUT',
        body: JSON.stringify(updated),
    });

    alert('设置已保存');
    loadStatus();
});

// Gesture canvas
const canvas = document.getElementById('gesture-canvas');
const ctx = canvas.getContext('2d');
let drawing = false;
let points = [];

canvas.addEventListener('mousedown', e => {
    drawing = true;
    points = [];
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.beginPath();
    ctx.moveTo(e.offsetX, e.offsetY);
    points.push([e.offsetX, e.offsetY]);
});

canvas.addEventListener('mousemove', e => {
    if (!drawing) return;
    ctx.lineTo(e.offsetX, e.offsetY);
    ctx.strokeStyle = '#6366f1';
    ctx.lineWidth = 3;
    ctx.stroke();
    points.push([e.offsetX, e.offsetY]);
});

canvas.addEventListener('mouseup', () => { drawing = false; });
canvas.addEventListener('mouseleave', () => { drawing = false; });

document.getElementById('btn-clear-canvas').addEventListener('click', () => {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    points = [];
    document.getElementById('trajectory-result').textContent = '';
});

document.getElementById('btn-record-gesture').addEventListener('click', async () => {
    const name = document.getElementById('trajectory-name').value.trim();
    if (!name) { alert('请输入手势名称'); return; }
    if (points.length < 10) { alert('请先在画布上绘制手势'); return; }

    const data = await api('/api/gestures/record', {
        method: 'POST',
        body: JSON.stringify({ name, points }),
    });
    document.getElementById('trajectory-result').textContent = `已录制: ${data.message}`;
});

document.getElementById('btn-test-gesture').addEventListener('click', async () => {
    if (points.length < 10) { alert('请先在画布上绘制手势'); return; }

    const data = await api('/api/gestures/test', {
        method: 'POST',
        body: JSON.stringify({ name: 'test', points }),
    });
    const result = data.matched
        ? `识别结果: ${data.matched} (置信度: ${data.score})`
        : `未识别 (最高置信度: ${data.score})`;
    document.getElementById('trajectory-result').textContent = result;
});

// Devices
document.getElementById('btn-refresh-devices').addEventListener('click', loadDevices);

async function loadDevices() {
    const data = await api('/api/devices');
    const list = document.getElementById('devices-list');
    if (data.devices.length === 0) {
        list.innerHTML = '<p class="hint">未检测到罗技鼠标设备</p>';
        return;
    }
    list.innerHTML = data.devices.map(d => `
        <div class="device-card">
            <h4>${d.name}</h4>
            <p>VID: ${d.vid} | PID: ${d.pid}</p>
            <p>${d.product || d.manufacturer}</p>
        </div>
    `).join('');
}

// Init
loadStatus();
loadProfiles();

setInterval(loadStatus, 5000);
