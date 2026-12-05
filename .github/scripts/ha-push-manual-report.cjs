'use strict';
// Independent, passive contract. Sources are separate trusted-owner inputs,
// never an authenticated object merely because JSON names its producer.
// No network, admission API or CLI lives in this module.
const crypto = require('node:crypto');
const MAX = 16384, CLAIM_MAX = 8192;
function fail() { throw Error('invalid passive HA push report'); }
function need(v) { if (!v) fail(); }
function object(v, names) {
  need(v !== null && typeof v === 'object' && !Array.isArray(v) && Object.getPrototypeOf(v) === Object.prototype);
  const got=Object.keys(v).sort(), wanted=[...names].sort();
  need(got.length===wanted.length && got.every((k,i)=>k===wanted[i]));
}
function integer(v,lo=0,hi=Number.MAX_SAFE_INTEGER) { need(typeof v==='number' && Number.isSafeInteger(v) && v>=lo && v<=hi); }
function same(a,b) {
  if (typeof a!==typeof b || a===null || b===null) return a===b;
  if (Array.isArray(a) || Array.isArray(b)) return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>same(x,b[i]));
  if (typeof a==='object') {
    const ak=Object.keys(a).sort(),bk=Object.keys(b).sort();
    return ak.length===bk.length&&ak.every((k,i)=>k===bk[i]&&same(a[k],b[k]));
  }
  return a===b;
}
function canonical(v) {
  if (v===null || ['string','boolean','number'].includes(typeof v)) return JSON.stringify(v);
  if (Array.isArray(v)) return '['+v.map(canonical).join(',')+']';
  need(typeof v==='object');
  return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
}
function bytes(v) { return Buffer.byteLength(canonical(v),'utf8'); }
function digest(v) { return crypto.createHash('sha256').update(canonical(v),'utf8').digest('hex'); }
function hex(v,n) { need(typeof v==='string' && new RegExp('^[a-f0-9]{'+n+'}$').test(v)); }
const CONFIG={network:'bridge',readonly_rootfs:true,privileged:false,pid_mode:'',cgroupns:'private',
  memory_bytes:1073741824,memory_swap:1073741824,pids:128,cap_drop:['ALL'],cap_add:['SETUID','SETGID','KILL'],
  security:['no-new-privileges'],log_driver:'none',environment:{injected:false,profile:'python-3.14-slim-35caba83-linux-amd64',effective_matches_image:true},mounts:[
    {type:'bind',target:'/source',readonly:true},{type:'volume',target:'/run/hoben',readonly:false}],
  tmpfs:{'/tmp':'rw,noexec,nosuid,size=32m,mode=1777'},entrypoint:['python','-I','/source/scripts/ha_session_guard.py'],mode:'ha-push-nominal',working_dir:'/source',network_disabled:false,stdin:{open:true,once:true,attached:true},limits:{memory_bytes:1073741824,pids:128,useful_ms:300000,process_ms:360000}};
const WORKER={argv:['/usr/local/bin/python','-I','/source/scripts/ha_push_nominal_worker.py'],uid:65534,gid:65534,cap_eff:0,
  no_new_privileges:true,environment_names:['HA_DEADLINE_NS','HA_EVIDENCE_FD','HA_IDENTITY_FD','PATH']};
const NATIVE=['repository','event','actor','triggering_actor','ref','sha','workflow_sha','run_id','run_attempt','environment','admission_result','collect_result'];
const SUP=['context','source_sha','image_sha256','arm_ms','deadline_ms','config','started','stopped_ms','removed_ms','running','pid_zero','oom_killed','pids_limited','guardian_sha256'];
const GUARD=['context','arm_ms','deadline_ms','worker_deadline_ms','worker','spawn_ms','received_ms','exit_ms','exit_code','reaped','identity_bytes','identity_pipe_closed','report_pipe_closed','claim_sha256','cgroup'];
const TIMING=['adapter_start_ms','initial_ms','observation_end_ms','cleanup_end_ms','ha_stop_end_ms'];
const ROOT=['schema','scenario','execution','native','supervisor','guardian','budgets','claim','outcome'];
function budget(arm,end) {
  integer(arm);integer(end);need(end-arm>40000&&end-arm<=360000);
  return {adapter_end_ms:end-30000,collection_end_ms:end-40000,ha_stop_end_ms:end-20000,
    process_end_ms:end,cleanup_ms:10000,ha_stop_ms:10000,reaping_ms:20000};
}
function native(n) {
  object(n,NATIVE);
  for (const [k,v] of Object.entries({repository:'Guillaume0385/ha-hoben-community',event:'workflow_dispatch',actor:'Guillaume0385',triggering_actor:'Guillaume0385',ref:'refs/heads/experimental',environment:'hoben-live'})) need(n[k]===v);
  hex(n.sha,40);need(n.workflow_sha===n.sha);integer(n.run_id,1);integer(n.run_attempt,1,1);
  for(const k of ['admission_result','collect_result']) need(['success','failure','cancelled','skipped'].includes(n[k]));
}
// Implement the local logical checks independently, not through Python or the
// active campaign validators. This layer grants no authority to offline data.
const FIN=['attempts','generation','read_generation','read_sequence','loss_generation','active','stopped','cleanup_failed'];
const CLEAN=['completed','client_stopped','session_cleaned','tasks_reaped','transport_detached','stream_closed','loss_free'];
const WIRE=['connects','opens','reads','forbidden','tls_policy_verified'];
const FAULTS=['initial','loss','application','witness','clock','cancelled','internal'];
function local(r) {
  object(r,['schema','scenario','execution','boundary_proven','limits','started','startup_ms','elapsed_ms','end','wire','initial','updates','final','cleanup','faults','outcome']);
  integer(r.schema,1,1);need(r.scenario==='ha-push-nominal'&&r.execution==='offline'&&r.boundary_proven===false);
  need(same(r.limits,{initial_ms:10000,observation_ms:300000,cleanup_ms:10000}));need(typeof r.started==='boolean');
  object(r.final,FIN);integer(r.final.attempts,0,64);
  for(const k of ['generation','read_generation','read_sequence','loss_generation']) if(r.final[k]!==null)integer(r.final[k],1,64);
  for(const k of ['active','stopped','cleanup_failed'])need(typeof r.final[k]==='boolean');
  integer(r.startup_ms,0,10000);integer(r.elapsed_ms,0,300000);need(['complete','deadline','error','not_run'].includes(r.end));
  object(r.wire,WIRE);for(const k of ['connects','opens','reads','forbidden'])integer(r.wire[k],0,64);
  need(typeof r.wire.tls_policy_verified==='boolean');
  if(r.initial!==null){object(r.initial,['generation','sequence','applied']);integer(r.initial.generation,1,64);integer(r.initial.sequence,1,64);need(typeof r.initial.applied==='boolean');}
  need(Array.isArray(r.updates)&&r.updates.length<=64);let prev=-1;
  r.updates.forEach((u,i)=>{object(u,['generation','sequence','at_ms','applied']);integer(u.generation,1,64);integer(u.sequence,i+1,i+1);integer(u.at_ms,0,299999);need(u.at_ms>=prev&&u.at_ms<=r.elapsed_ms&&typeof u.applied==='boolean');prev=u.at_ms;});
  object(r.cleanup,CLEAN);need(CLEAN.every(k=>typeof r.cleanup[k]==='boolean'));
  need(Array.isArray(r.faults)&&r.faults.every(f=>typeof f==='string'&&FAULTS.includes(f))&&same(r.faults,[...new Set(r.faults)].sort()));
  if(!r.started)need(r.end==='not_run'&&Object.values(r.final).every(v=>!v)&&r.initial===null&&r.updates.length===0&&r.faults.length===0&&r.startup_ms===0&&r.elapsed_ms===0&&Object.values(r.wire).every(v=>!v)&&Object.values(r.cleanup).every(v=>!v));
  else {need(r.end!=='not_run');if(r.end==='deadline')need(r.elapsed_ms===300000&&r.updates.length<2);if(r.end==='error')need(r.faults.length>0);}
  const healthy={attempts:1,generation:1,read_generation:1,read_sequence:1,loss_generation:null,active:true,stopped:false,cleanup_failed:false};
  const bad=r.faults.length>0||r.wire.connects!==1||r.wire.opens!==1||r.wire.reads!==1||r.wire.forbidden!==0||!r.wire.tls_policy_verified||!same(r.initial,{generation:1,sequence:1,applied:true})||r.startup_ms>=10000||!same(r.final,healthy)||!CLEAN.every(k=>r.cleanup[k])||r.updates.some(u=>u.generation!==1||!u.applied);
  const result=!r.started?'NOT RUN':bad?'FAILURE':r.updates.length>=2?(r.end==='complete'?'SUCCESS':'FAILURE'):r.end==='deadline'?'INCONCLUSIVE':'FAILURE';
  need(r.outcome===result&&bytes(r)<=8192);
}
function notRun(){return {schema:1,scenario:'ha-push-manual-contract',execution:'passive',native:null,supervisor:null,guardian:null,budgets:null,claim:null,outcome:'NOT RUN'};}
function _build(claim,sources) {
  object(sources,['native','supervisor','guardian']);const n=sources.native,s=sources.supervisor,g=sources.guardian;
  if(n===null){need(s===null&&g===null&&claim===null);return notRun();}
  native(n);
  const binding={sha:n.sha,run_id:n.run_id,run_attempt:n.run_attempt};
  if(s===null){need(n.collect_result==='skipped'&&g===null&&claim===null);return notRun();}
  object(s,SUP);need(same(s.context,binding)&&s.source_sha===n.sha);hex(s.image_sha256,64);need(same(s.config,CONFIG));
  const b=budget(s.arm_ms,s.deadline_ms);
  for(const k of ['started','running','pid_zero','oom_killed','pids_limited'])need(typeof s[k]==='boolean');
  for(const k of ['stopped_ms','removed_ms'])if(s[k]!==null)integer(s[k],s.arm_ms);
  if(!s.started){need(g===null&&claim===null&&s.guardian_sha256===null&&s.stopped_ms===null&&s.removed_ms===null&&!s.running&&s.pid_zero);return notRun();}
  need(n.admission_result==='success'&&n.collect_result!=='skipped');object(g,GUARD);
  integer(g.arm_ms);integer(g.deadline_ms);need(same(g.context,binding)&&g.arm_ms===s.arm_ms&&g.deadline_ms===s.deadline_ms&&same(g.worker,WORKER));
  integer(g.worker_deadline_ms);need(g.worker_deadline_ms===b.ha_stop_end_ms);
  for(const k of ['spawn_ms','received_ms'])integer(g[k],s.arm_ms);need(g.spawn_ms<=g.received_ms);
  if(g.exit_ms!==null)integer(g.exit_ms,g.received_ms);if(g.exit_code!==null)integer(g.exit_code,0,255);
  for(const k of ['reaped','identity_pipe_closed','report_pipe_closed'])need(typeof g[k]==='boolean');
  need(!g.reaped||(g.exit_ms!==null&&g.exit_code!==null));integer(g.identity_bytes,1,512);
  const metrics=g.cgroup;object(metrics,['memory_bytes','pids','swap','oom_killed','pids_limited']);
  integer(metrics.memory_bytes,1073741824,1073741824);integer(metrics.pids,128,128);integer(metrics.swap,0,0);
  need(typeof metrics.oom_killed==='boolean'&&typeof metrics.pids_limited==='boolean');
  object(claim,['schema','kind','adapter_end_ms','timing','local']);integer(claim.schema,1,1);need(claim.kind==='owner-observation');integer(claim.adapter_end_ms);need(claim.adapter_end_ms===b.adapter_end_ms);
  const t=claim.timing,r=claim.local;object(t,TIMING);
  for(const k of TIMING.filter(k=>k!=='initial_ms'))integer(t[k],g.spawn_ms);
  if(t.initial_ms!==null){integer(t.initial_ms,t.adapter_start_ms);need(t.initial_ms<=t.observation_end_ms);}
  need(t.adapter_start_ms<=t.observation_end_ms&&t.observation_end_ms<=t.cleanup_end_ms&&t.cleanup_end_ms<=t.ha_stop_end_ms&&t.ha_stop_end_ms<=g.received_ms);
  local(r);need(r.started===true);const at=t.initial_ms;
  need((at===null)===(r.initial===null));
  need(r.startup_ms===Math.min(10000,(at===null?t.observation_end_ms:at)-t.adapter_start_ms));
  need(r.elapsed_ms===(at===null?0:Math.min(300000,t.observation_end_ms-at)));
  need(bytes(claim)<=CLAIM_MAX);hex(g.claim_sha256,64);need(g.claim_sha256===digest(claim));
  hex(s.guardian_sha256,64);const receipt={schema:1,profile:'ha-push-nominal',claim,guardian:g};need(bytes(receipt)<=8192);need(s.guardian_sha256===digest(receipt));
  if(g.exit_ms!==null&&s.stopped_ms!==null)need(g.exit_ms<=s.stopped_ms);
  if(s.stopped_ms!==null&&s.removed_ms!==null)need(s.stopped_ms<=s.removed_ms);
  let bad=metrics.oom_killed||metrics.pids_limited||n.collect_result!=='success'||r.outcome==='FAILURE'||s.running||!s.pid_zero||s.oom_killed||s.pids_limited||s.stopped_ms===null||s.removed_ms===null||s.removed_ms>=b.process_end_ms||!g.reaped||g.exit_code!==0||g.exit_ms===null||g.exit_ms>=b.ha_stop_end_ms||!g.identity_pipe_closed||!g.report_pipe_closed||t.observation_end_ms>b.collection_end_ms||t.cleanup_end_ms>=Math.min(t.observation_end_ms+10000,b.adapter_end_ms)||t.ha_stop_end_ms>=Math.min(t.cleanup_end_ms+10000,b.ha_stop_end_ms);
  if(at!==null){bad ||= at-t.adapter_start_ms>=10000;bad ||= r.updates.some(u=>at+u.at_ms>=Math.min(at+300000,b.collection_end_ms));}
  const report={schema:1,scenario:'ha-push-manual-contract',execution:'passive',native:n,supervisor:s,guardian:g,budgets:b,claim,outcome:bad?'FAILURE':r.outcome};
  need(bytes(report)<=MAX);return JSON.parse(canonical(report));
}
function build(claim,sources){try{return _build(claim,sources);}catch(_){fail();}}
function validate(report,sources){try{object(report,ROOT);need(same(report,build(report.claim,sources)));return report;}catch(_){fail();}}
function encode(report,sources){return canonical(validate(report,sources));}
function parse(text,sourcesText){try{need(typeof text==='string'&&typeof sourcesText==='string'&&Buffer.byteLength(text,'utf8')<=MAX&&Buffer.byteLength(sourcesText,'utf8')<=MAX);const r=JSON.parse(text),s=JSON.parse(sourcesText);need(canonical(r)===text&&canonical(s)===sourcesText);return validate(r,s);}catch(_){fail();}}
module.exports={build,validate,encode,parse,budget,canonical};
