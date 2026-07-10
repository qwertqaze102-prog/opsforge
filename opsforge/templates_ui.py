UI_HTML = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>OpsForge</title>
<style>
body{margin:0;font-family:system-ui,Segoe UI,Roboto,Arial;background:#0f172a;color:#e5e7eb}
.wrap{max-width:1100px;margin:0 auto;padding:24px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:18px 0}
.card{background:#111827;border:1px solid #1f2937;border-radius:12px;padding:14px}
table{width:100%;border-collapse:collapse} th,td{border-bottom:1px solid #1f2937;padding:8px;text-align:left}
input,button{background:#0b1220;color:#e5e7eb;border:1px solid #334155;border-radius:8px;padding:8px}
button{background:#38bdf8;color:#082f49;border:0;font-weight:700;cursor:pointer}
.row{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}.muted{color:#94a3b8}
</style></head><body><div class="wrap">
<h1>OpsForge</h1><div class="muted">Operations platform · inventory · checks · jobs · audit</div>
<div class="grid">
<div class="card"><div class="muted">Hosts</div><div id="c-hosts">-</div></div>
<div class="card"><div class="muted">Failing checks</div><div id="c-fail">-</div></div>
<div class="card"><div class="muted">Active jobs</div><div id="c-jobs">-</div></div>
</div>
<div class="card"><h3>Add host</h3><div class="row">
<input id="name" placeholder="name" value="web-01"/>
<input id="address" placeholder="address" value="https://example.com"/>
<input id="env" placeholder="env" value="prod"/>
<input id="role" placeholder="role" value="web"/>
<button onclick="addHost()">Create</button>
<button onclick="runSweep()">Enqueue health sweep</button>
</div></div>
<div class="card" style="margin-top:12px"><h3>Hosts</h3>
<table><thead><tr><th>ID</th><th>Name</th><th>Address</th><th>Env</th><th>Role</th></tr></thead><tbody id="hosts"></tbody></table></div>
<div class="card" style="margin-top:12px"><h3>Jobs</h3>
<table><thead><tr><th>ID</th><th>Type</th><th>Status</th><th>Updated</th></tr></thead><tbody id="jobs"></tbody></table></div>
</div><script>
const KEY=localStorage.getItem('OPSFORGE_API_KEY')||'dev-secret-key';async function api(path,opts={}){const headers=Object.assign({'X-API-Key':KEY,'Content-Type':'application/json'},opts.headers||{});const res=await fetch(path,Object.assign({},opts,{headers})); if(!res.ok) throw new Error(await res.text()); return res.json();}async function refresh(){const s=await api('/api/v1/stats');document.getElementById('c-hosts').textContent=s.hosts;document.getElementById('c-fail').textContent=s.failing_checks;document.getElementById('c-jobs').textContent=s.active_jobs;const hosts=await api('/api/v1/hosts');document.getElementById('hosts').innerHTML=hosts.items.map(h=>`<tr><td>${h.id}</td><td>${h.name}</td><td>${h.address}</td><td>${h.env}</td><td>${h.role}</td></tr>`).join('');const jobs=await api('/api/v1/jobs');document.getElementById('jobs').innerHTML=jobs.items.map(j=>`<tr><td>${j.id}</td><td>${j.type}</td><td>${j.status}</td><td>${j.updated_at}</td></tr>`).join('');}async function addHost(){await api('/api/v1/hosts',{method:'POST',body:JSON.stringify({name:name.value,address:address.value,env:env.value,role:role.value})});const hosts=await api('/api/v1/hosts'); const host=hosts.items.find(h=>h.name===name.value);if(host && (host.address.startsWith('http://')||host.address.startsWith('https://'))){await api('/api/v1/hosts/'+host.id+'/checks',{method:'POST',body:JSON.stringify({name:'http',url:host.address,interval_sec:60})});} refresh();}async function runSweep(){await api('/api/v1/jobs',{method:'POST',body:JSON.stringify({type:'health_sweep',payload:{}})}); refresh();}refresh(); setInterval(refresh,3000);
</script></body></html>'''
