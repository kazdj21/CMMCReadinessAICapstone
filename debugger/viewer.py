"""Build a self-contained HTML page for inspecting recorded trace events."""
from __future__ import annotations

import json


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CRAI Visual Trace</title><style>
:root{font:15px/1.5 system-ui,Segoe UI,sans-serif;color:#172033;background:#f4f6fa}body{margin:0}header{background:#10243b;color:#fff;padding:24px 5vw}header h1{margin:0 0 5px}main{max-width:1200px;margin:24px auto;padding:0 18px}.notice{background:#fff6d9;border-left:5px solid #d79c00;padding:12px 16px;margin-bottom:18px}.layout{display:grid;grid-template-columns:minmax(220px,300px) 1fr;gap:18px}.steps,.detail{background:white;border:1px solid #dce2eb;border-radius:10px;padding:15px}.step{display:block;text-align:left;width:100%;margin:6px 0;padding:11px;border:1px solid #d5dce6;border-radius:7px;background:white;cursor:pointer;color:inherit}.step.active{border-color:#1769aa;box-shadow:0 0 0 2px #d7edff}.step.error{border-left:5px solid #bd3333}.step.blocked{border-left:5px solid #d79c00}.step.success{border-left:5px solid #26804b}.badge{font-size:12px;text-transform:uppercase;font-weight:700;color:#526174}.detail h2{margin-top:0}.code{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f5f8;padding:12px;border-radius:6px;font:13px/1.45 Consolas,monospace}.cols{display:grid;grid-template-columns:1fr 1fr;gap:14px}.muted{color:#66758a}.duration{font-variant-numeric:tabular-nums}@media(max-width:760px){.layout,.cols{grid-template-columns:1fr}}
</style></head><body><header><h1>CRAI Visual Trace</h1><div id="summary"></div></header><main>
<div class="notice"><strong>Prototype trace:</strong> this runs current core services in a temporary fictional workspace. It does not call an LLM. The model step is shown as blocked because no trained artifact is available.</div>
<div class="layout"><nav class="steps" aria-label="Execution steps"><h2>Execution steps</h2><div id="step-list"></div></nav><section class="detail" aria-live="polite"><div id="detail"></div></section></div></main>
<script id="trace-data" type="application/json">__TRACE_DATA__</script><script>
const trace=JSON.parse(document.getElementById('trace-data').textContent);document.getElementById('summary').textContent=trace.summary;
const list=document.getElementById('step-list'),detail=document.getElementById('detail');
function show(index){const event=trace.events[index];document.querySelectorAll('.step').forEach((button,i)=>button.classList.toggle('active',i===index));detail.replaceChildren();
 const title=document.createElement('h2');title.textContent=`${event.step}. ${event.title}`;detail.append(title);
 const meta=document.createElement('p');meta.className='muted';meta.textContent=`${event.function} · ${event.status} · ${event.duration_ms} ms`;detail.append(meta);
 const cols=document.createElement('div');cols.className='cols';
 for(const [label,value] of [['Inputs',event.inputs],['Outputs',event.outputs]]){const box=document.createElement('div');const h=document.createElement('h3');h.textContent=label;const pre=document.createElement('pre');pre.className='code';pre.textContent=JSON.stringify(value,null,2);box.append(h,pre);cols.append(box)}detail.append(cols);
 if(event.error){const h=document.createElement('h3');h.textContent='Error / blocked reason';const pre=document.createElement('pre');pre.className='code';pre.textContent=JSON.stringify(event.error,null,2);detail.append(h,pre)}
}
trace.events.forEach((event,index)=>{const b=document.createElement('button');b.className=`step ${event.status}`;b.innerHTML='';const name=document.createElement('strong');name.textContent=event.title;const status=document.createElement('div');status.className='badge';status.textContent=event.status;b.append(name,status);b.onclick=()=>show(index);list.append(b)});
if(trace.events.length)show(0);else detail.textContent='No trace events were recorded.';
</script></body></html>"""


def render_viewer(trace: dict) -> str:
    """Inject JSON safely so all displayed values are rendered as text, not HTML."""
    payload = json.dumps(trace, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return HTML.replace("__TRACE_DATA__", payload)
