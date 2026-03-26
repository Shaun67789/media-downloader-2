// Handle Tab Switching
function switchTab(viewName) {
    document.querySelectorAll('.view').forEach(v => v.classList.add('hidden'));
    document.getElementById(`view-${viewName}`).classList.remove('hidden');
    // Change URL hash without scrolling
    history.pushState(null, null, viewName === 'downloader' ? '/' : `#${viewName}`);
}

window.addEventListener('hashchange', checkHash);
window.addEventListener('DOMContentLoaded', checkHash);

function checkHash() {
    const hash = window.location.hash.substring(1);
    if(hash === 'admin') {
        switchTab('admin');
        const lp = document.getElementById('admin-login-box');
        const db = document.getElementById('admin-dashboard');
        if(!sessionStorage.getItem('adminPwd')) {
            lp.classList.remove('hidden');
            db.classList.add('hidden');
        } else {
            lp.classList.add('hidden');
            db.classList.remove('hidden');
            loadAdminStats();
            loadAdminKeys();
        }
    } else if (hash === 'api-docs') {
        switchTab('api-docs');
    } else {
        switchTab('downloader');
    }
}

// Code Examples tabs
function showCode(lang) {
    document.querySelectorAll('.code-block').forEach(cb => cb.classList.add('hidden'));
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`code-${lang}`).classList.remove('hidden');
    event.target.classList.add('active');
}

// Download Process
document.getElementById('download-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const url = document.getElementById('media-url').value;
    if(!url) return;

    const btnText = document.querySelector('.btn-text');
    const loader = document.getElementById('dl-loader');
    const resBox = document.getElementById('result-box');
    const resTitle = document.getElementById('result-title');
    const resLink = document.getElementById('result-link');
    const resErr = document.getElementById('result-error');

    btnText.classList.add('hidden');
    loader.classList.remove('hidden');
    resBox.classList.add('hidden');
    resLink.classList.add('hidden');
    resErr.classList.add('hidden');

    try {
        const res = await fetch('/api/v1/download', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ url: url })
        });
        
        const data = await res.json();
        
        resBox.classList.remove('hidden');
        if (res.ok && data.success) {
            resBox.style.background = 'rgba(16, 185, 129, 0.1)';
            resBox.style.borderColor = 'rgba(16, 185, 129, 0.2)';
            resTitle.textContent = data.title;
            resLink.href = data.download_url;
            // The file name from the API is what we prompt for download
            resLink.download = data.filename; 
            resLink.classList.remove('hidden');
        } else {
            throw new Error(data.detail || 'Download failed');
        }
    } catch (err) {
        resBox.style.background = 'rgba(239, 68, 68, 0.1)';
        resBox.style.borderColor = 'rgba(239, 68, 68, 0.2)';
        resTitle.textContent = "Error";
        resErr.textContent = err.message;
        resErr.classList.remove('hidden');
    } finally {
        btnText.classList.remove('hidden');
        loader.classList.add('hidden');
    }
});

// Admin Logic
async function loginAdmin() {
    const pwd = document.getElementById('admin-pwd').value;
    const errObj = document.getElementById('admin-error');
    errObj.classList.add('hidden');
    
    // Test fetch stats to verify
    try {
        const r = await fetch('/api/v1/admin/stats', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ admin_password: pwd })
        });
        
        if (r.ok) {
            sessionStorage.setItem('adminPwd', pwd);
            checkHash(); // Reload view
        } else {
            throw new Error("Invalid password");
        }
    } catch(err) {
        errObj.textContent = err.message;
        errObj.classList.remove('hidden');
    }
}

async function loadAdminStats() {
    const pwd = sessionStorage.getItem('adminPwd');
    const r = await fetch('/api/v1/admin/stats', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_password: pwd })
    });
    if(r.ok) {
        const data = await r.json();
        document.getElementById('stat-downloads').textContent = data.total_downloads;
        document.getElementById('stat-requests').textContent = data.total_requests;
        document.getElementById('stat-kb').textContent = data.total_bandwidth_mb + " MB";
    }
}

async function loadAdminKeys() {
    const pwd = sessionStorage.getItem('adminPwd');
    const r = await fetch('/api/v1/admin/keys/list', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_password: pwd })
    });
    if(r.ok) {
        const data = await r.json();
        const KL = document.getElementById('keys-list');
        KL.innerHTML = '';
        data.forEach(k => {
            KL.innerHTML += `
            <div class="key-item">
                <div>
                    <strong>${k.name}</strong> 
                    <span style="color:#94a3b8; font-size:0.9em;">(${k.requests_used} / ${k.request_limit === 0 ? '∞' : k.request_limit} used)</span>
                    <br><code style="background:rgba(0,0,0,0.5); padding:2px 5px; border-radius:4px; font-size:0.85em; margin-top:5px; display:inline-block">${k.key}</code>
                </div>
                <span style="color: ${k.is_active ? '#10b981' : '#ef4444'}">${k.is_active ? 'Active' : 'Inactive'}</span>
            </div>`;
        });
    }
}

async function createAdminKey() {
    const pwd = sessionStorage.getItem('adminPwd');
    const name = document.getElementById('new-key-name').value;
    const limit = document.getElementById('new-key-limit').value || 0;
    
    if(!name) return alert("Enter client name");

    const r = await fetch('/api/v1/admin/keys', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ admin_password: pwd, name: name, request_limit: parseInt(limit) })
    });
    
    if(r.ok) {
        document.getElementById('new-key-name').value = '';
        document.getElementById('new-key-limit').value = '';
        loadAdminKeys();
    } else {
        alert("Failed to create key");
    }
}
