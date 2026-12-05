'use strict';
// Result runner only; no admission, identity or transport API exists here.
const fs=require('node:fs'),path=require('node:path');
const proof=require('./ha-push-manual-report.cjs');
const need=v=>{if(!v)throw Error('nominal_report_refused');};
function native(env) {
  const repo='Guillaume0385/ha-hoben-community';
  for(const [k,v] of Object.entries({GITHUB_REPOSITORY:repo,GITHUB_ACTIONS:'true',
    GITHUB_EVENT_NAME:'workflow_dispatch',GITHUB_ACTOR:'Guillaume0385',
    GITHUB_TRIGGERING_ACTOR:'Guillaume0385',GITHUB_REF:'refs/heads/experimental',
    GITHUB_RUN_ATTEMPT:'1',GITHUB_JOB:'result',
    GITHUB_WORKFLOW_REF:repo+'/.github/workflows/hoben-ha-manual.yml@refs/heads/experimental'}))need(env[k]===v);
  need(/^[a-f0-9]{40}$/.test(env.GITHUB_SHA)&&env.GITHUB_WORKFLOW_SHA===env.GITHUB_SHA);
  need(/^[1-9][0-9]{0,14}$/.test(env.GITHUB_RUN_ID));
  const eventFile=fs.lstatSync(env.GITHUB_EVENT_PATH);need(eventFile.isFile()&&!eventFile.isSymbolicLink()&&eventFile.size<=262144);
  const event=JSON.parse(fs.readFileSync(env.GITHUB_EVENT_PATH,'utf8'));
  need(event.inputs&&Object.keys(event.inputs).join()==='scenario'&&event.inputs.scenario==='ha-push-nominal');
  return {repository:repo,event:'workflow_dispatch',actor:'Guillaume0385',triggering_actor:'Guillaume0385',
    ref:env.GITHUB_REF,sha:env.GITHUB_SHA,workflow_sha:env.GITHUB_WORKFLOW_SHA,
    run_id:Number(env.GITHUB_RUN_ID),run_attempt:1,environment:'hoben-live',
    admission_result:env.ADMISSION_RESULT,collect_result:env.COLLECT_RESULT};
}
function sources(env) {
  const n=native(env),encoded=env.OWNERS_B64||'';need(encoded.length<=22000);
  let owners=null;
  if(encoded){const data=Buffer.from(encoded,'base64');need(data.length<=16384&&data.toString('base64')===encoded);
    const text=new TextDecoder('utf-8',{fatal:true}).decode(data);owners=JSON.parse(text);
    need(proof.canonical(owners)===text&&Object.keys(owners).sort().join()==='claim,guardian,supervisor');}
  return {native:n,supervisor:owners===null?null:owners.supervisor,guardian:owners===null?null:owners.guardian};
}
function publish(env=process.env) {
  const expected=sources(env),folder=path.join(env.RUNNER_TEMP,'hoben-push-published');
  const file=path.join(folder,'report.json'),stat=fs.lstatSync(file);
  need(stat.isFile()&&!stat.isSymbolicLink()&&stat.size<=16384&&!fs.lstatSync(folder).isSymbolicLink());
  const report=proof.parse(fs.readFileSync(file,'utf8'),proof.canonical(expected));
  const summary=['## HA nominal push — '+report.outcome,'',
    'Preuves indépendantes du workflow, du superviseur et du gardien ; aucune donnée domestique.',
    'Une notification n’est pas une nouvelle lecture. Aucun résultat réel présumé.',''];
  fs.appendFileSync(env.GITHUB_STEP_SUMMARY,summary.join('\n'));
  fs.appendFileSync(env.GITHUB_OUTPUT,'report=true\n');
  return report.outcome==='SUCCESS'?0:1;
}
if(require.main===module){try{need(process.argv.length===3&&process.argv[2]==='publish');process.exitCode=publish();}
  catch(_){try{fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY,'## HA nominal push — FAILURE\n\nPreuve requise absente ou refusée ; aucune non-exécution déduite.\n');}catch(_){}
    console.error('::error::nominal_report_refused');process.exitCode=1;}}
module.exports={native,sources,publish};
