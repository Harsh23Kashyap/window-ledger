'use strict';
const $ = id => document.getElementById(id);
const names = {reference_heap:'Reference heap', guarded_list:'Guarded list control', guarded_bitmap:'Guarded window', overflow_window:'Window + overflow'};
let catalog, record, selected, step=0, arm='overflow_window', tenant=0, timer=null, limit=48, prior=null, token=0, motionOff=false;
const key='window-ledger-review-v1';
const encode = obj => new TextEncoder().encode(JSON.stringify(obj));
function canonical(obj){if(Array.isArray(obj)) return '['+obj.map(canonical).join(',')+']'; if(obj && typeof obj==='object') return '{'+Object.keys(obj).sort().map(k=>JSON.stringify(k)+':'+canonical(obj[k])).join(',')+'}';return JSON.stringify(obj);}
async function hash(bytes){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(x=>x.toString(16).padStart(2,'0')).join('');}
async function get(url, expected){const res=await fetch(url,{cache:'no-store'});if(!res.ok)throw Error(`Evidence request returned ${res.status}.`);const body=await res.arrayBuffer();if(await hash(body)!==expected)throw Error('Evidence checksum did not match.');return body;}
function escape(value){return String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function stop(){if(timer) clearInterval(timer);timer=null;$('play').textContent='Play trace';}
function workspace(id){stop();document.querySelectorAll('.workspace').forEach(x=>x.hidden=x.id!==id);document.querySelectorAll('[data-workspace]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.workspace===id)));if(id==='traces'&&catalog)browse();}
function view(){return {id:selected?.id,step,arm,tenant};}
function remember(){prior=view();}
function fail(error){stop();record=null;$('evidence').hidden=true;$('retry').hidden=false;$('status').textContent=error.message+' Retry to load verified evidence. Export is unavailable until verification succeeds.';$('verdict').textContent='The saved evidence could not be verified.';}
async function load(id,position=0,keepPrior=true){const sequence=++token;stop();if(keepPrior)remember();record=null;$('evidence').hidden=true;$('retry').hidden=true;$('status').textContent='Loading and verifying the saved trace…';try{
 const entry=catalog.traces.find(x=>x.id===id);if(!entry)throw Error('This trace is absent from the frozen index.');selected=entry;
 const body=await get('data/'+entry.shard,catalog.shards[entry.shard]);
 if(typeof DecompressionStream==='undefined')throw Error('This browser cannot open the compressed evidence. Use a current browser.');
 const stream=new Blob([body]).stream().pipeThrough(new DecompressionStream('gzip'));
 const items=JSON.parse(await new Response(stream).text());const found=items.find(x=>x.input.id===id);
 if(!found || await hash(new TextEncoder().encode(canonical(found)))!==entry.sha256)throw Error('The selected trace did not match its saved checksum.');
 if(sequence!==token)return;record=found;step=Math.max(0,Math.min(position,record.input.events.length-1));tenant=Math.min(tenant,entry.tenants-1);
 $('tenant').innerHTML=Array.from({length:entry.tenants},(_,i)=>`<option value="${i}">Tenant ${i+1}</option>`).join('');$('tenant').value=tenant;
 $('event').max=record.input.events.length-1;$('evidence').hidden=false;$('status').textContent='Verified saved trace: '+id;render();
 }catch(error){if(sequence===token)fail(error);}}
function stateFor(which){for(let i=step;i>=0;i--)if(record.input.events[i].tenant===tenant)return record.saved.events[i][which].state;
 const state={pending:[],base:0,advances:0,primary_bank:0,bitmaps:[0,0],banks:[[],[]],spill:[]};return state;}
function describe(result){if(result.status==='removed')return 'Removed #'+result.key[1]+' · priority '+result.key[0];return {accepted:'Accepted',full:'Rejected: full',invalid:'Rejected: negative priority',late:'Rejected: before current base',far_future:'Rejected: beyond both windows',empty:'Empty queue'}[result.status];}
function chips(keys){return keys.length?keys.map(k=>`<span class="item">#${k[1]} · p ${k[0]}</span>`).join(''):'<p class="caption">No pending items.</p>';}
function bankSvg(counts){const dark=document.body.classList.contains('dark');const ink=dark?'#b7d5e0':'#315868',line=dark?'#9eb1b9':'#70838b';const width=counts.length*28;return `<svg viewBox="0 0 ${width} 36" aria-hidden="true">${counts.map((n,i)=>`<g><rect x="${i*28+2}" y="4" width="22" height="24" rx="3" fill="${n?ink:'none'}" stroke="${line}"/><path d="M${i*28+6} 32h14" stroke="${line}"/>${n?`<circle cx="${i*28+13}" cy="16" r="3" fill="${dark?'#202e35':'#f9fbfb'}"/>`:''}</g>`).join('')}</svg>`;}
function render(){if(!record)return;const event=record.input.events[step], row=record.saved.events[step];$('event').value=step;$('event-label').textContent=`${step+1} / ${record.input.events.length}`;
 const loss=row.guarded_bitmap.result.status==='accepted'&&row.overflow_window.result.status==='full';const gain=row.overflow_window.result.status==='accepted'&&row.guarded_bitmap.result.status!=='accepted';
 $('verdict').textContent=loss?'Room for this event. Or room for the earlier one.':gain?'The extra heap admits what the window refuses.':'Follow the next admission.';
 $('trace-label').textContent=record.input.id+(record.input.id===catalog.default.id?' — '+catalog.default.selection: ' — saved '+record.input.cohort+' trace');
 $('trace-meta').textContent=`Span ${record.input.span} per bank · capacity ${record.input.capacity} per tenant · ${selected.gains} overflow-only / ${selected.losses} guarded-only admissions`;
 $('event-description').innerHTML=`<strong>${event.op==='push'?'Enqueue priority '+event.priority:'Dequeue minimum'}</strong><span>Tenant ${event.tenant+1} · ${step<record.input.input_events?'input request':'registered drain request'} · event #${step}</span>`;
 $('comparison').innerHTML=Object.entries(names).map(([a,n])=>`<div class="answer ${a==='overflow_window'&&loss?'loss':''}"><strong>${n}</strong><span>${escape(describe(row[a].result))}</span></div>`).join('');
 const state=stateFor(arm), span=record.input.span;
 if(arm==='reference_heap'||arm==='guarded_list'){
 $('diagram').innerHTML=`<section class="bank"><h3 class="bank-title">${names[arm]}</h3><p class="caption">Absolute priority order${arm==='guarded_list'?`; current base ${state.base}`:''}. Smallest key first.</p><div class="items">${chips(state.pending)}</div></section>`;
 }else{
 const primary=state.primary_bank;let html='';for(let physical=0;physical<2;physical++){
 const relative=physical^primary,lo=state.base+relative*span;const buckets=state.banks[physical]||[];const keys=buckets.flat();
 html+=`<section class="bank"><h3 class="bank-title">Physical bank ${physical} · ${relative?'secondary':'primary'}</h3><p class="caption">Absolute priorities [${lo}, ${lo+span}) · ${keys.length} items</p>${bankSvg(Array.from({length:span},(_,i)=>(buckets[i]||[]).length))}<div class="items">${chips(keys)}</div></section>`;
 }if(arm==='overflow_window')html+=`<section class="bank overflow"><h3 class="bank-title">Separate overflow heap · ${state.spill.length} items</h3><p class="caption">Absolute-key comparison. Counts toward the same capacity.</p><div class="items">${chips(state.spill)}</div></section>`;$('diagram').innerHTML=html;
 }
 $('bank-caption').textContent=`${state.pending.length} / ${record.input.capacity} live items for tenant ${tenant+1}. ${event.tenant!==tenant?'The current request belongs to another tenant; this is the last recorded state of the selected tenant. ':''}Blocks indicate occupied priority buckets; item chips preserve exact identities and priorities.`;
 $('state-json').textContent=JSON.stringify(state,null,2);$('back').disabled=step===0;$('next').disabled=step===record.input.events.length-1;$('play').disabled=$('next').disabled;$('export').disabled=false;
}
function advance(delta){if(!record)return;remember();step=Math.max(0,Math.min(step+delta,record.input.events.length-1));render();}
function browse(){const term=$('search').value.trim().toLowerCase(),filter=$('filter').value;const rows=catalog.traces.filter(x=>x.id.toLowerCase().includes(term)&&(filter==='all'||filter==='loss'&&x.losses>0||filter==='gain'&&x.gains>0||filter==='long'&&x.cohort==='long'));
 $('search-count').textContent=rows.length?`${Math.min(limit,rows.length)} of ${rows.length.toLocaleString()} matching traces`:'No matching traces. Clear search to return to the complete census.';
 $('trace-list').innerHTML=rows.slice(0,limit).map(x=>`<div class="trace-row"><div><strong>${escape(x.id)}</strong><p>Span ${x.span} · capacity ${x.capacity} · ${x.tenants} tenant(s) · ${x.gains} overflow-only / ${x.losses} guarded-only</p></div><button data-trace="${escape(x.id)}">Inspect trace</button></div>`).join('');$('more').hidden=rows.length<=limit;}
function noteStatus(text){$('status').textContent=text;}
function download(body,name,type){const url=URL.createObjectURL(new Blob([body],{type}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function restore(v){arm=v.arm;tenant=v.tenant;$('arm').value=arm;return load(v.id,v.step,false);}
document.querySelectorAll('[data-workspace]').forEach(b=>b.addEventListener('click',()=>workspace(b.dataset.workspace)));
$('source-link').addEventListener('click',()=>workspace('study'));
document.addEventListener('click',e=>{if(e.target.closest('a[href="#desk"]'))workspace('desk');});
if(location.hash==='#study')workspace('study');
$('next').onclick=()=>{stop();advance(1);};$('back').onclick=()=>{stop();advance(-1);};$('stop').onclick=stop;
$('event').oninput=()=>{stop();remember();step=Number($('event').value);render();};
$('arm').onchange=()=>{stop();remember();arm=$('arm').value;render();};$('tenant').onchange=()=>{stop();remember();tenant=Number($('tenant').value);render();};
$('motion').onclick=()=>{motionOff=!motionOff;stop();$('motion').setAttribute('aria-pressed',String(motionOff));$('motion').textContent=motionOff?'Motion disabled':'Motion off';};
$('play').onclick=()=>{if(timer){stop();return;}if(motionOff||matchMedia('(prefers-reduced-motion: reduce)').matches){noteStatus('Animation is off. Use Next event to inspect the static states.');return;}let played=0;$('play').textContent='Pause trace';timer=setInterval(()=>{advance(1);played++;if(played>=12||step===record.input.events.length-1){stop();noteStatus('Replay paused. Continue with Next event or Play trace.');}},900);};
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});new IntersectionObserver(entries=>{if(!entries[0].isIntersecting)stop();},{threshold:.05}).observe($('desk'));
$('search').oninput=$('filter').onchange=()=>{limit=48;if(catalog)browse();};$('clear-search').onclick=()=>{$('search').value='';$('filter').value='all';limit=48;browse();};$('more').onclick=()=>{limit+=48;browse();};
$('trace-list').onclick=e=>{const b=e.target.closest('[data-trace]');if(b){workspace('desk');load(b.dataset.trace);$('desk').focus();}};
$('save').onclick=()=>{if(!record)return;try{localStorage.setItem(key,JSON.stringify({...view(),note:$('note').value}));noteStatus('Review saved on this device. Nothing was submitted.');}catch{noteStatus('This browser could not save the review. Export it to keep a copy.');}};
$('clear').onclick=()=>{try{localStorage.removeItem(key);$('note').value='';noteStatus('Saved review cleared on this device.');}catch{noteStatus('Local storage is unavailable.');}};
$('undo').onclick=()=>{if(prior){const v=prior;prior=view();restore(v);}else noteStatus('There is no previous view to restore.');};
$('export').onclick=()=>{if(!record)return;download(JSON.stringify({kind:'verified_saved_trace_with_separate_personal_review',source_record_sha256:selected.sha256,index_sha256:document.querySelector('meta[name=evidence-sha256]').content,verified_saved_record:record,personal_review:{note:$('note').value,view:view()},scope:'Authored serial replay, not hardware timing or a live scheduler'},null,2),record.input.id+'-review.json','application/json');noteStatus('Verified trace exported with your separate note.');};
$('retry').onclick=()=>start();$('theme').onclick=()=>{document.body.classList.toggle('dark');$('theme').textContent=document.body.classList.contains('dark')?'Light view':'Dark view';if(record)render();};
async function start(){try{const body=await get('data/index.json.gz',document.querySelector('meta[name=evidence-sha256]').content);if(typeof DecompressionStream==='undefined')throw Error('This browser cannot open compressed evidence. Use a current browser.');catalog=JSON.parse(await new Response(new Blob([body]).stream().pipeThrough(new DecompressionStream('gzip'))).text());let saved;try{saved=JSON.parse(localStorage.getItem(key));}catch{}if(saved&&catalog.traces.some(x=>x.id===saved.id)){$('note').value=saved.note||'';await restore(saved);}else await load(catalog.default.id,catalog.default.step,false);}catch(error){fail(error);}}
// A contrast-inverting cursor appears only while a fine pointer is moving.
if(matchMedia('(pointer:fine)').matches){const dot=document.createElement('div'),ring=document.createElement('div');dot.className='cursor-dot';ring.className='cursor-ring';document.body.append(dot,ring);let idle;document.addEventListener('pointermove',e=>{dot.style.transform=`translate(${e.clientX-4}px,${e.clientY-4}px)`;ring.style.transform=`translate(${e.clientX-14}px,${e.clientY-14}px)`;document.body.classList.add('cursor-on');clearTimeout(idle);idle=setTimeout(()=>document.body.classList.remove('cursor-on'),2000);});document.addEventListener('pointerout',e=>{if(!e.relatedTarget)document.body.classList.remove('cursor-on');});}
start();
