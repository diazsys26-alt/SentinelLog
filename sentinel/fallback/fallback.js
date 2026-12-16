(() => {
  const $ = selector => document.querySelector(selector);
  const state = { token: '', overview: null, incidents: [], decision: null, scope: 'once', period: '7d', query: '', selectedIndex: 0, ribbonPicked: false, busy: false };
  const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }[char]));
  const fmt = value => Number(value || 0).toLocaleString('es-PE');
  const date = value => { if (!value) return '—'; const parsed = new Date(String(value).replace(' ', 'T')); return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleString('es-PE', { dateStyle:'medium', timeStyle:'short' }); };
  const severityName = key => ({ critica:'Crítica', alta:'Alta', media:'Media' }[key] || key);
  const typeName = key => ({ fuerza_bruta:'Fuerza bruta', rociado_contrasenas:'Password spraying', acceso_comprometido:'Acceso comprometido' }[key] || key);
  const statusName = key => ({ abierto:'Abierto', investigando:'Investigando', resuelto:'Resuelto', falso_positivo:'Falso positivo' }[key] || key);
  const alert = message => { $('#alert').textContent = message; $('#alert').hidden = !message; };
  async function api(url, options={}) {
    const response = await fetch(url, { ...options, headers: { ...(options.body ? {'Content-Type':'application/json'} : {}), ...(options.headers || {}) } });
    const type = response.headers.get('content-type') || '';
    const payload = type.includes('application/json') ? await response.json() : await response.blob();
    if (!response.ok) throw new Error(payload.error || `Error HTTP ${response.status}`);
    return payload;
  }
  async function load() {
    if (state.busy) return; state.busy = true; $('#refresh').textContent = '⟳ Actualizando';
    try {
      const [overview, incidents] = await Promise.all([
        api(`/api/overview?period=${state.period}`),
        api(`/api/incidents?state=${encodeURIComponent($('#state').value)}&severity=${encodeURIComponent($('#severity-filter').value)}&q=${encodeURIComponent($('#query').value)}`),
      ]);
      state.overview = overview; state.incidents = incidents.items || [];
      if (!state.ribbonPicked && overview.hourly?.length) state.selectedIndex = overview.hourly.length - 1;
      render();
      $('#updated').textContent = new Date().toLocaleTimeString('es-PE'); alert('');
    } catch (error) { alert(error.message); }
    finally { state.busy = false; $('#refresh').textContent = '⟳ Actualizar'; }
  }
  function renderMetrics() {
    const m = state.overview.metrics;
    const cards = [
      ['EVENTOS ANALIZADOS',m.events,`${fmt(m.success)} autenticaciones correctas`,'⌁'],
      ['INTENTOS FALLIDOS',m.failed,`${m.failure_rate}% del registro`,'↗'],
      ['INCIDENTES ACTIVOS',m.active_incidents,`${m.critical_active} críticos pendientes`,'⚑'],
      ['IPS OBSERVADAS',m.unique_ips,'Orígenes únicos en los logs','◎'],
      ['TASA DE ACCESO',`${m.success_rate}%`,'Autenticaciones correctas','✓'],
    ];
    $('#metrics').innerHTML = cards.map((c,i)=>`<article class="metric" data-metric="${i}"><div class="metric-top"><span>${c[0]}</span><b class="metric-symbol">${c[3]}</b></div><div class="metric-value">${fmtOrString(c[1])}</div><div class="metric-foot">${esc(c[2])}</div></article>`).join('');
    document.querySelectorAll('.metric').forEach(card=>card.addEventListener('pointermove',e=>{const r=card.getBoundingClientRect();card.style.setProperty('--mx',`${e.clientX-r.left}px`);card.style.setProperty('--my',`${e.clientY-r.top}px`);}));
  }
  const fmtOrString = value => typeof value === 'string' ? esc(value) : fmt(value);
  function renderRibbon() {
    const data = state.overview.hourly || []; const width=720,height=190,left=12,right=12,top=16,bottom=30;
    const max=Math.max(1,...data.map(p=>p.value||0));
    const points=data.map((p,i)=>({x:left+i/Math.max(1,data.length-1)*(width-left-right),y:top+(1-(p.value||0)/max)*(height-top-bottom)}));
    const line=points.map((p,i)=>`${i?'L':'M'} ${p.x} ${p.y}`).join(' ');
    const area=`${line} L ${points.at(-1)?.x||left} ${height-bottom} L ${points[0]?.x||left} ${height-bottom} Z`;
    const index=Math.min(state.selectedIndex,Math.max(0,data.length-1));const current=data[index]||{label:'—',value:0};const previous=data[Math.max(0,index-1)]||current;const delta=(current.value||0)-(previous.value||0);
    $('#ribbon-value').innerHTML=`${fmt(current.value)} <em>eventos</em>`;$('#ribbon-delta').textContent=index===0?'Punto inicial':`${delta>0?'+':''}${fmt(delta)} vs. punto anterior`;
    $('#ribbon').innerHTML=`<svg viewBox="0 0 ${width} ${height}" role="slider" aria-label="Explorar fallos por hora" aria-valuemin="0" aria-valuemax="${Math.max(0,data.length-1)}" aria-valuenow="${index}" tabindex="0"><defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#59dce8" stop-opacity=".27"/><stop offset="1" stop-color="#59dce8" stop-opacity="0"/></linearGradient></defs>${[.25,.5,.75,1].map(r=>`<line class="gridline" x1="${left}" x2="${width-right}" y1="${top+(height-top-bottom)*r}" y2="${top+(height-top-bottom)*r}"/>`).join('')}<path d="${area}" fill="url(#area)"/><path class="line" d="${line}"/><line class="cursor" x1="${points[index]?.x||left}" x2="${points[index]?.x||left}" y1="${top}" y2="${height-bottom}"/>${points.map((p,i)=>`<circle class="dot ${i===index?'active':''}" cx="${p.x}" cy="${p.y}" r="${i===index?5.6:2.4}"/>`).join('')}${data.map((p,i)=>i%2===0||i===data.length-1?`<text x="${points[i].x}" y="${height-9}" text-anchor="middle">${esc(p.label)}</text>`:'').join('')}</svg>`;
    const svg=$('#ribbon svg');
    const choose=e=>{const r=svg.getBoundingClientRect();const ratio=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width));state.selectedIndex=Math.round(ratio*(data.length-1));state.ribbonPicked=true;renderRibbon();};
    svg.addEventListener('pointerdown',choose);svg.addEventListener('pointermove',choose);svg.addEventListener('keydown',e=>{if(e.key==='ArrowRight'){state.selectedIndex=Math.min(data.length-1,state.selectedIndex+1);state.ribbonPicked=true;renderRibbon();}if(e.key==='ArrowLeft'){state.selectedIndex=Math.max(0,state.selectedIndex-1);state.ribbonPicked=true;renderRibbon();}if(e.key==='Home'){state.selectedIndex=0;state.ribbonPicked=true;renderRibbon();}if(e.key==='End'){state.selectedIndex=data.length-1;state.ribbonPicked=true;renderRibbon();}});
  }
  function renderDaily() {
    const data=state.overview.timeline||[];const max=Math.max(1,...data.map(p=>p.events||0));
    $('#daily').innerHTML=data.map(p=>`<div class="day" title="${esc(p.date)} · ${p.events} eventos"><div class="daytrack"><div class="dayfill" style="height:${Math.max(3,(p.events/max)*100)}%"><i class="dayfail" style="height:${p.events?(p.failed/p.events)*100:0}%"></i></div></div><span>${esc(p.label)}</span><small>${fmt(p.events)}</small></div>`).join('');
  }
  function renderSeverity() {
    const data=state.overview.severity||{};const total=Object.values(data).reduce((a,b)=>a+b,0)||1;
    $('#severity').innerHTML=['critica','alta','media'].map(k=>`<div class="sevrow"><span>${severityName(k)}</span><div class="bar"><i class="${k}" style="width:${(data[k]||0)/total*100}%"></i></div><b>${fmt(data[k]||0)}</b></div>`).join('');
    const m=state.overview.metrics;$('#composition').innerHTML=`<small>COMPOSICIÓN DEL REGISTRO</small><div class="composition-track"><i style="width:${m.events?m.success/m.events*100:0}%"></i><i style="width:${m.events?m.failed/m.events*100:0}%"></i></div><div class="composition-foot"><span>Correctos · ${fmt(m.success)}</span><span>Fallidos · ${fmt(m.failed)}</span></div>`;
  }
  function renderIPs() {
    const data=state.overview.top_ips||[];const max=Math.max(1,...data.map(x=>x.failed));
    $('#ips').innerHTML=data.length?data.map((x,i)=>`<div class="iprow"><span>0${i+1}</span><code>${esc(x.ip)}</code><div class="ipbar"><i style="width:${x.failed/max*100}%"></i></div><b>${fmt(x.failed)}</b></div>`).join(''):'<div class="empty">No hay fallos registrados.</div>';
  }
  function renderIncidents() {
    $('#count').innerHTML=`${fmt(state.incidents.length)} <small>resultados</small>`;
    $('#incidents-body').innerHTML=state.incidents.length?state.incidents.map(item=>`<tr><td><span class="pill ${esc(item.severidad)}">${severityName(item.severidad)}</span></td><td><b>${typeName(item.tipo)}</b><small>Incidente #${item.id}</small></td><td><code>${esc(item.ip)}</code><small>${fmt(item.intentos)} fallos · ${esc(item.usuarios)}</small></td><td>${date(item.inicio)}<small>hasta ${date(item.fin)}</small></td><td><select class="state-select" data-status="${item.id}" aria-label="Cambiar estado de incidente ${item.id}">${[['abierto','Abierto'],['investigando','Investigando'],['resuelto','Resuelto'],['falso_positivo','Falso positivo']].map(([v,l])=>`<option value="${v}" ${item.estado===v?'selected':''}>${l}</option>`).join('')}</select></td><td><button class="view" data-detail="${item.id}" aria-label="Ver incidente ${item.id}">↗</button></td></tr>`).join(''):'<tr><td colspan="6"><div class="empty">No hay incidentes que coincidan con estos filtros.</div></td></tr>';
  }
  function render() {renderMetrics();renderRibbon();renderDaily();renderSeverity();renderIPs();renderIncidents();}
  async function statusChange(id,value) {try{await api(`/api/incidents/${id}/status`,{method:'POST',body:JSON.stringify({token:state.token,estado:value})});await load();}catch(error){alert(error.message);}}
  async function showDetail(id) {
    try{const item=await api(`/api/incidents/${id}`);$('#detail-title').textContent=`Incidente #${item.id}`;$('#detail-body').innerHTML=`<div class="detail-summary"><span class="pill ${esc(item.severidad)}">${severityName(item.severidad)}</span><h3>${typeName(item.tipo)}</h3><code>${esc(item.ip)}</code><p>${fmt(item.intentos)} fallos · ${esc(item.usuarios)}</p></div><div class="detail-meta"><div><small>INICIO</small><b>${date(item.inicio)}</b></div><div><small>FIN</small><b>${date(item.fin)}</b></div><div><small>ESTADO</small><b>${statusName(item.estado)}</b></div></div><h3>Eventos relacionados</h3><div class="evidence">${(item.evidence||[]).map(e=>`<div class="evidence-row"><i class="${e.exito?'ok':'fail'}"></i><div><b>${e.exito?'Autenticación correcta':'Intento fallido'}</b><small>${esc(e.usuario)} · ${date(e.ts)}</small></div></div>`).join('')||'<p class="footline">No se encontraron eventos relacionados.</p>'}</div><div class="raw"><h3>Registro original</h3>${(item.evidence||[]).slice(0,5).map(e=>`<pre>${esc(e.crudo)}</pre>`).join('')}</div>`;$('#drawer').hidden=false;}catch(error){alert(error.message);}
  }
  async function permission(decision) {
    try{await api('/api/permissions/export',{method:'POST',body:JSON.stringify({token:state.token,decision,scope:state.scope})});state.decision=decision;renderGate();alert('');}catch(error){alert(error.message);}
  }
  function renderGate() {
    const allowed=state.decision==='allow';const denied=state.decision==='deny';
    $('#gate-title').textContent=allowed?'Acceso autorizado':denied?'Acceso denegado':'¿Autorizar exportación?';
    $('#gate-description').textContent=allowed?(state.scope==='once'?'Solo para esta exportación':'Durante esta sesión'):denied?'No se concedió acceso':'El módulo de reportes solicita permiso para preparar el paquete de evidencias.';
    $('#gate-controls').hidden=allowed||denied;$('#undo').hidden=!(allowed||denied);$('#export').hidden=!allowed;
    document.querySelectorAll('[data-scope]').forEach(button=>button.classList.toggle('selected',button.dataset.scope===state.scope));
  }
  async function exportReports() {
    try{const response=await fetch('/api/reports/export',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:state.token})});if(!response.ok){const body=await response.json();throw new Error(body.error||'No se pudo exportar');}const blob=await response.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='sentinellog-reportes.zip';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);if(state.scope==='once')await permission(null);}catch(error){alert(error.message);}
  }
  async function init(){try{const session=await api('/api/session');state.token=session.token;await load();}catch(error){alert(error.message);}}
  $('#refresh').addEventListener('click',load);$('#period').addEventListener('change',e=>{state.period=e.target.value;load();});
  $('#state').addEventListener('change',load);$('#severity-filter').addEventListener('change',load);let searchTimer;$('#query').addEventListener('input',()=>{clearTimeout(searchTimer);searchTimer=setTimeout(load,220);});
  $('#incidents-body').addEventListener('change',e=>{const id=e.target.dataset.status;if(id)statusChange(id,e.target.value);});$('#incidents-body').addEventListener('click',e=>{const id=e.target.dataset.detail;if(id)showDetail(id);});
  document.querySelectorAll('[data-scope]').forEach(button=>button.addEventListener('click',()=>{state.scope=button.dataset.scope;renderGate();}));$('#allow').addEventListener('click',()=>permission('allow'));$('#deny').addEventListener('click',()=>permission('deny'));$('#undo').addEventListener('click',()=>permission(null));$('#export').addEventListener('click',exportReports);
  $('#close-detail').addEventListener('click',()=>$('#drawer').hidden=true);$('#drawer').addEventListener('click',e=>{if(e.target===$('#drawer'))$('#drawer').hidden=true;});
  document.querySelectorAll('.sidebar nav a').forEach(a=>a.addEventListener('click',()=>{document.querySelectorAll('.sidebar nav a').forEach(x=>x.classList.remove('active'));a.classList.add('active');}));
  document.addEventListener('keydown',e=>{if(e.key==='/'&&!['INPUT','TEXTAREA'].includes(document.activeElement.tagName)){e.preventDefault();$('#query').focus();}if(e.key==='Escape')$('#drawer').hidden=true;});
  init();setInterval(()=>{if(!document.hidden)load();},15000);
})();
