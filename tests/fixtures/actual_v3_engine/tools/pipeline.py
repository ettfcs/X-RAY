#!/usr/bin/env python3
"""V3 manual local-first engineering sidecar CLI. No agent scheduling, GitHub access or automatic stage advancement."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import uuid
from pathlib import Path
from contract import (ROOT,STAGES,utc,source_id_for,source_scan,diff_source,impacts,
    atom_json,atom_bytes,read_json,json_bytes,sha_bytes,sha_file,schema_errors,verify_source_baseline,
    verify_manifest,verify_ledger,snapshot_integrity,STAGE_TRANSITIONS)
VERSION='3.0'
PHASE_FILES={
 '00A':'00_PRODUCT_TRUTH.md','00B':'00_PRODUCT_TRUTH.md','01':'01_UNIVERSAL_SYSTEM_XRAY.md',
 '02':'02_DOMAIN_DEEP_AUDIT.md','03':'03_CROSS_SYSTEM_AUDIT.md',
 '04':'04_ENGINEERING_BLUEPRINT.md','05':'05_CONTROLLED_IMPLEMENTATION.md',
 '06':'06_SYSTEM_ACCEPTANCE_EVOLUTION.md'}

def error(msg):raise RuntimeError(msg)
def state_path(ws):return ws/'state'/'project-state.json'
def ledger_path(ws):return ws/'project-ledger.json'
def existing(ws):
 if not state_path(ws).is_file():error('Project state not found. Run init first.')
 try:return read_json(state_path(ws))
 except (ValueError,OSError) as e:error(f'Invalid project state JSON: {e}')
def slug(s):return re.sub('[^a-z0-9-]+','-',s.lower()).strip('-')[:40] or 'project'
def assert_inside(ws,rel):
 p=(ws/rel).resolve()
 if not p.is_relative_to(ws.resolve()):error('Path escapes sidecar: '+str(rel))
 return p

def save_source(ws,state,manifest):
 """Immutable saved metadata; never copy user source contents into engineering area."""
 mpath=ws/'baselines'/'sources'/f"source-{manifest['fingerprint']}.json"
 if mpath.exists():
  existing=read_json(mpath)
  for field in ('project_id','source_id','fingerprint','files'):
   if existing.get(field)!=manifest.get(field):error('Source snapshot hash collision or corrupted immutable baseline')
 else:atom_json(mpath,manifest)
 return mpath.relative_to(ws).as_posix()

def new_baseline(ws,state,manifest):
 mp=save_source(ws,state,manifest)
 return {'branch':manifest['branch'],'commit':manifest['commit'],
         'mode':manifest['mode'],'source_id':state['source_id'],
         'fingerprint':manifest['fingerprint'],'manifest_path':mp,
         'captured_at':utc(),'scope':manifest['scope_note']}

def initial_ledger(state):
 cb=state['code_baseline']
 return {'schema_version':VERSION,'project_id':state['project_id'],'source_id':state['source_id'],
         'generated_at':utc(),
         'code_baseline':{'repository':state['source_repo_path'],'branch':cb['branch'],
          'commit':cb['commit'],'source_id':cb['source_id'],'fingerprint':cb['fingerprint'],
          'manifest_path':cb['manifest_path'],'mode':cb['mode']},
         'intent_baseline':{'version':'UNCONFIRMED','approval_state':'DRAFT'},
         'nodes':[],'relationships':[],'flows':[],'requirements':[],'decisions':[],
         'evidence':[],'investigations':[],'findings':[],'work_packages':[],
         'verifications':[],'gates':[],'unknowns':[],'coverage':[]}

def cmd_init(args):
 repo=Path(args.repo).expanduser().resolve();ws=Path(args.workspace).expanduser().resolve()
 if not repo.is_dir():error('Repository directory does not exist')
 if ws==repo or ws.is_relative_to(repo):error('Engineering sidecar must be outside source repository')
 if ws.exists() and any(ws.iterdir()):error('Sidecar is not empty; refusing overwrite')
 project_id=slug(args.name)+'-'+hashlib.sha256(str(repo).encode()).hexdigest()[:12]
 state={'schema_version':VERSION,'framework_version':VERSION,
        'project_id':project_id,'source_id':source_id_for(repo),'project_name':args.name,
        'source_repo_path':str(repo),'engineering_workspace_path':str(ws),
        'code_baseline':{},
        'intent_baseline':{'version':None,'approval_state':'DRAFT','snapshot_path':None,
                           'sha256_manifest':None,'owner_approval_ref':None},
        'manual_stage_selection':True,'stage_order':STAGES,'active_stage':None,
        'stages':{s:{'status':'NOT_STARTED','gate':'UNASSESSED','artifacts':[],'updated_at':None} for s in STAGES},
        'last_session_handoff':'SESSION_HANDOFF.md','notes':'No next stage starts automatically.'}
 ws.mkdir(parents=True,exist_ok=True)
 for d in ['state/transactions','launch','00-product-truth/requirements',
   '00-product-truth/behavior-specs','00-product-truth/adrs','00-product-truth/contracts',
   '00-product-truth/accepted-baselines','01-system-xray/phase2/prompts','01-system-xray/atlas',
   '02-domain-audits/investigations','03-unified-audit','04-engineering-blueprint/implementation-packages',
   '05-implementation','06-system-acceptance','evidence','sessions','baselines/sources','baselines/drift']:
  (ws/d).mkdir(parents=True,exist_ok=True)
 m=source_scan(repo,project_id,state['source_id'])
 state['code_baseline']=new_baseline(ws,state,m)
 atom_json(state_path(ws),state)
 atom_json(ledger_path(ws),initial_ledger(state))
 atom_json(ws/'state'/'documents-index.json',{'documents':[],'coverage':'NOT_INSPECTED','last_reviewed':None})
 atom_json(ws/'state'/'project-policy.json',{'version':'3.0','policy_source':'user-supplied; refresh on each new session',
    'max_helper_agents':3,'max_active_writers':1,'max_independent_reviews_per_deliverable':1,
    'helpers_may_delegate':False,'allow_automatic_stage_advance':False,
    'limits_are_upper_bounds_not_targets':True})
 (ws/'project-context.md').write_text(
  f'# Project context\n\nProject: {args.name}\nProject ID: `{project_id}`\n'
  f'Local source: `{repo}`\nEngineering sidecar: `{ws}`\nFramework: `{ROOT}`\n'
  f'Working tree fingerprint: `{m["fingerprint"]}`\n'
  'Owner intent: UNCONFIRMED. Source code does not define owner intent.\n',encoding='utf-8')
 (ws/'SESSION_HANDOFF.md').write_text('# Initial handoff\nNo analysis completed. Begin 00A after checking local source fingerprint.\n',encoding='utf-8')
 (ws/'DOCS_AUTHORITY.md').write_text('# Documentation authority\nCurrent: sidecar draft. Accepted snapshot only via explicit owner approval.\n',encoding='utf-8')
 print('INITIALIZED',ws,'\nproject_id:',project_id,
       '\nlocal source:',repo,'\nsource fingerprint:',m['fingerprint'],
       '\ntracked/untracked inventory files:',len(m['files']),
       '\nexcluded sensitive paths:',m['excluded_sensitive_count'],
       '\nNEXT: prepare --stage 00A (manual)')

def source_status(ws,state,ledger=None):
 source=Path(state['source_repo_path']);base=state['code_baseline']
 manifest_path=assert_inside(ws,base['manifest_path']);saved=read_json(manifest_path)
 current=source_scan(source,state['project_id'],state['source_id'])
 changed=diff_source(saved,current)
 drift=(current['fingerprint']!=base['fingerprint'] or current.get('commit')!=base.get('commit') or
        bool(saved.get('unreadable')) or bool(current.get('unreadable')))
 mp=ws/'01-system-xray/phase2/investigation-manifest.json'
 try:inv=read_json(mp) if mp.exists() else None
 except Exception:inv=None
 impact=impacts(ws,changed,ledger or {},inv)
 return current,changed,drift,impact

def cmd_snapshot_source(args):
 ws=Path(args.workspace).resolve();state=existing(ws);ledger=read_json(ledger_path(ws))
 check_identity(ws,state,ledger)
 if not args.reason.strip():error('A specific --reason is required to rebaseline source')
 current,diff,drift,impact=source_status(ws,state,ledger)
 if not drift:print('UNCHANGED: current local source already matches baseline');return
 old=state['code_baseline'].copy();new=new_baseline(ws,state,current)
 report={'project_id':state['project_id'],'timestamp':utc(),'reason':args.reason,
         'old_baseline':old,'new_baseline':new,'changed_files':diff,'impacts':impact,
         'action_required':'Coordinator must reconcile possibly stale evidence and affected investigations; no automatic PASS.'}
 report_path=ws/'baselines'/'drift'/f'drift-{uuid.uuid4().hex[:12]}.json'
 atom_json(report_path,report)
 state['code_baseline']=new
 ledger['code_baseline'].update({'branch':new['branch'],'commit':new['commit'],'mode':new['mode'],
  'fingerprint':new['fingerprint'],'manifest_path':new['manifest_path']})
 ledger['generated_at']=utc()
 # Atomic per-file writes, preserved old baseline via immutable manifests; a failed concurrent write is detected by check.
 atom_json(ledger_path(ws),ledger);atom_json(state_path(ws),state)
 print('SOURCE REBASELINED',new['fingerprint'],'\nDRIFT REPORT',report_path)
 print('STALE evidence candidates:',impact['affected_evidence_ids'],'investigations:',impact['affected_investigation_ids'])

def check_identity(ws,state,ledger):
 errors=[]
 for field in ['project_id','source_id']:
  if state.get(field)!=ledger.get(field):errors.append(f'{field} mismatch state vs ledger')
 repo=Path(state.get('source_repo_path','/invalid')).resolve()
 if repo.is_dir() and source_id_for(repo)!=state.get('source_id'):errors.append('source_id mismatch for local source')
 if Path(state.get('engineering_workspace_path','/invalid')).resolve()!=ws.resolve():errors.append('engineering_workspace_path mismatch')
 cb=state.get('code_baseline',{});lc=ledger.get('code_baseline',{})
 for key in ['source_id','fingerprint','commit','branch','manifest_path','mode']:
  if cb.get(key)!=lc.get(key):errors.append(f'code_baseline.{key} mismatch state vs ledger')
 ib=state.get('intent_baseline',{});li=ledger.get('intent_baseline',{})
 if ib.get('version') is not None:
  for key in ['version','approval_state']:
   if ib.get(key)!=li.get(key):errors.append(f'intent_baseline.{key} mismatch state vs ledger')
 else:
  if li.get('version') not in (None,'UNCONFIRMED'):errors.append('unlocked intent but ledger claims version')
  if ib.get('approval_state')!=li.get('approval_state'):errors.append('unlocked intent approval_state mismatch')
  if ib.get('approval_state')!='DRAFT':errors.append('unlocked intent cannot be APPROVED or PARTIAL without a snapshot')
 return errors

def validate_files(ws,print_sections=True):
 """Unified verification: schema + semantic references + identity + source + file-set + role transitions.
 No stage gate is auto-approved.
 """
 errors=[];warnings=[];components={}
 try:state=existing(ws);ledger=read_json(ledger_path(ws))
 except (RuntimeError,OSError,ValueError) as e:
  return [f'INPUT: {e}'],[],{}
 for label,obj,schema in [('STATE',state,'project-state.schema.json'),('LEDGER',ledger,'project-ledger.schema.json')]:
  e=schema_errors(obj,schema);components[label]=e;errors.extend(f'{label}: {x}' for x in e)
 if components['STATE'] or components['LEDGER']:
  components['REFERENCES']=['SKIPPED: invalid schema'];components['IDENTITY']=['SKIPPED: invalid schema']
  return errors,warnings,components
 idem=check_identity(ws,state,ledger)
 errors += [f'IDENTITY: {x}' for x in idem];components['IDENTITY']=idem
 ref=verify_ledger(ledger);errors += [f'REFERENCES: {x}' for x in ref];components['REFERENCES']=ref
 src_manifest=verify_source_baseline(ws,state,ledger);components['SOURCE_MANIFEST']=src_manifest;errors += [f'SOURCE_MANIFEST: {x}' for x in src_manifest]
 stage=[]
 if state.get('stage_order')!=STAGES:stage.append('stage_order mismatch')
 for st in STAGES:
  item=state.get('stages',{}).get(st,{})
  if item.get('gate')=='PASS' and not item.get('artifacts'):warnings.append(f'GATE: {st} PASS without artifact references; requires owner review')
 components['STAGES']=stage;errors.extend(f'STAGES: {x}' for x in stage)
 snap=snapshot_integrity(ws,state,ledger)
 components['INTENT_SNAPSHOT']=snap;errors.extend(f'INTENT_SNAPSHOT: {x}' for x in snap)
 mf_path=ws/'01-system-xray/phase2/investigation-manifest.json'
 if mf_path.exists():
  try:
   manifest=read_json(mf_path)
   errs=schema_errors(manifest,'investigation-manifest.schema.json')
   if not errs:errs+=verify_manifest(ws,manifest)
   refs={'node_ids':{n['id'] for n in ledger.get('nodes',[])},'flow_ids':{x['id'] for x in ledger.get('flows',[])},
         'related_requirement_ids':{x['id'] for x in ledger.get('requirements',[])}}
   for inv in manifest.get('investigations',[]) if not errs else []:
    for field,valid_ids in refs.items():
     for target in inv.get(field,[]):
      if target not in valid_ids:errs.append(f'{inv.get("id")}: manifest {field} unknown {target}')
   if manifest.get('project_id')!=state.get('project_id'):errs.append('project_id mismatch')
   if manifest.get('source_id')!=state.get('source_id'):errs.append('source_id mismatch')
   if manifest.get('code_fingerprint')!=state.get('code_baseline',{}).get('fingerprint'):
    warnings.append('MANIFEST: source baseline fingerprint stale; investigate affected scope')
   version=state.get('intent_baseline',{}).get('version') or 'UNCONFIRMED'
   if manifest.get('intent_version')!=version:warnings.append('MANIFEST: intent version stale')
   components['MANIFEST']=errs;errors.extend(f'MANIFEST: {x}' for x in errs)
  except (ValueError,OSError) as exc:
   errors.append(f'MANIFEST: invalid JSON or file: {exc}')
 else:components['MANIFEST']=[]
 try:
  current,diff,drift,impact=source_status(ws,state,ledger)
  if drift:
   warnings.append(f'SOURCE DRIFT: local content/commit differs; added={len(diff["added"])}, changed={len(diff["changed"])}, removed={len(diff["deleted"])}')
   warnings.append('SOURCE IMPACT: possible stale evidence '+','.join(impact['affected_evidence_ids'])+'; investigations '+','.join(impact['affected_investigation_ids']))
  components['SOURCE']={'status':'DRIFT' if drift else 'MATCH','changes':diff,'impacts':impact,'current_fingerprint':current['fingerprint']}
 except (OSError,ValueError,KeyError,RuntimeError) as exc:
  errors.append(f'SOURCE: failed to scan local working tree: {exc}');components['SOURCE']={'status':'ERROR'}
 if (ws/'state/transactions/freeze-intent.json').exists():errors.append('TRANSACTION: pending freeze-intent transaction; run recover-freeze')
 if not (ws/'state/project-policy.json').is_file():errors.append('POLICY: state/project-policy.json missing')
 else:
  try:
   policy=read_json(ws/'state/project-policy.json')
   p_errors=schema_errors(policy,'project-policy.schema.json')
   components['POLICY']=p_errors;errors.extend('POLICY: '+x for x in p_errors)
  except (OSError,ValueError) as exc:errors.append('POLICY: invalid JSON: '+str(exc))
 return errors,warnings,components

def cmd_check(args):
 ws=Path(args.workspace).resolve();errors,warnings,components=validate_files(ws)
 print('UNIFIED VALIDATION - mechanical only, not an engineering/owner acceptance')
 for k,v in components.items():
  if isinstance(v,list):print(f'[{k}]', 'PASS' if not v else f'FAIL ({len(v)})')
  elif isinstance(v,dict):print(f'[{k}]',v.get('status','RECORDED'))
 for e in errors:print('ERROR:',e)
 for w in warnings:print('WARNING:',w)
 print(f'ERRORS={len(errors)} WARNINGS={len(warnings)}')
 if any('VALIDATION_UNAVAILABLE' in x for x in errors):return 2
 if errors:return 1
 if any('SOURCE DRIFT' in x for x in warnings):return 3
 return 0

def cmd_status(args):
 ws=Path(args.workspace).resolve();state=existing(ws)
 print('Project',state['project_id'],'local repo',state['source_repo_path'])
 print('Baseline',state['code_baseline'].get('fingerprint'),'commit',state['code_baseline'].get('commit'))
 print('Intent',state['intent_baseline'].get('version'),'state',state['intent_baseline'].get('approval_state'))
 for s in STAGES:
  v=state['stages'].get(s,{})
  print(s,v.get('status'),v.get('gate'))
 try:
  _,changed,drift,impacts_data=source_status(ws,state)
  if drift:print('SOURCE DRIFT',changed,'possible impact',impacts_data)
  else:print('SOURCE MATCH')
 except Exception as e:print('SOURCE SCAN ERROR',e)

def cmd_prepare(args):
 ws=Path(args.workspace).resolve();state=existing(ws);stage=args.stage
 if args.coordinator and (args.investigation or args.work_package):error('--coordinator conflicts with scoped --investigation/--work-package')
 if args.investigation and (stage!='02' or args.work_package):error('--investigation is only allowed for stage 02 without --work-package')
 if args.work_package and stage!='05':error('--work-package is only allowed for stage 05')
 if stage=='02' and not(args.investigation or args.coordinator):error('Stage 02 requires --investigation INV-ID or --coordinator')
 if stage=='05' and not(args.work_package or args.coordinator):error('Stage 05 requires --work-package WP-ID or --coordinator')
 if args.coordinator: role='COORDINATOR'
 elif args.investigation:role='INVESTIGATOR'
 elif args.work_package:role='IMPLEMENTER'
 else:role='STAGE_OPERATOR'
 iid=args.investigation;wid=args.work_package
 for val,name,prefix in [(iid,'investigation','INV-'),(wid,'work package','WP-')]:
  if val and not re.fullmatch(re.escape(prefix)+r'[A-Za-z0-9_-]{1,80}',val):error(f'Invalid {name} ID')
 errors,warnings,parts=validate_files(ws)
 # Some schema issues are blockers even when no source modifications: do not emit an apparently usable launch prompt.
 if errors:error('Structural verification failed; run check/recover first: '+'; '.join(errors[:5]))
 ledger=read_json(ledger_path(ws))
 source=Path(state['source_repo_path']);current,changes,drift,impact=source_status(ws,state,ledger)
 # Refuse to create a scoped task with invented or unapproved identifiers.
 if stage=='02' and iid:
  mp=ws/'01-system-xray/phase2/investigation-manifest.json'
  if not mp.is_file():error('Investigator scope unavailable: Phase2 manifest missing; run Phase1/Phase2 coordinator first')
  inv=next((x for x in read_json(mp).get('investigations',[]) if x.get('id')==iid),None)
  if not inv:error(f'Investigator scope {iid} not declared in manifest')
 if stage=='05' and wid:
  item=next((w for w in ledger.get('work_packages',[]) if w.get('id')==wid),None)
  if not item or item.get('status') not in ('APPROVED','IN_PROGRESS') or not item.get('approved_by'):
   error(f'WP {wid} is not individually owner-approved in canonical ledger')
  if state['stages']['04']['gate']!='PASS':error('Stage04 gate not PASS; implementer launch refused')
  if drift:error('Local source changed since approved baseline; reconcile before implementer launch')
  if not (ws/'04-engineering-blueprint/implementation-packages'/(wid+'.md')).is_file():
   error(f'Approved WP brief missing: {wid}')
 blockers=[]
 if drift:blockers.append('LOCAL SOURCE DRIFT from recorded fingerprint; reconcile affected evidence or snapshot-source manually')
 if stage=='00B' and state['stages']['01']['gate']!='PASS':blockers.append('X-Ray gate is not PASS; continue only partial documentation')
 if stage=='01' and state['stages']['00A']['gate']!='PASS':blockers.append('00A foundation is not PASS; use only partial owner intent')
 if stage=='02':
  mp=ws/'01-system-xray/phase2/investigation-manifest.json'
  if not mp.is_file():blockers.append('Phase 2 manifest not available')
  elif iid and iid not in {x['id'] for x in read_json(mp).get('investigations',[])}:blockers.append(f'{iid} is not in current manifest')
 if stage=='05':
  if state['stages']['04']['gate']!='PASS':blockers.append('No approved Phase 4 gate; NO CODE EDITS')
  if wid and not (ws/'04-engineering-blueprint/implementation-packages'/f'{wid}.md').is_file():blockers.append('WP document missing')
 if stage in ['02','03','04','05','06'] and state['intent_baseline'].get('approval_state')!='APPROVED':
  blockers.append('Intent is not fully APPROVED; block only work depending on unresolved critical decisions; safe read-only analysis may continue')
 if (args.investigation or args.work_package) and blockers:
  # Produce prompt clearly with blockers, no silent success.
  pass
 rel_handoff=(f'02-domain-audits/investigations/{iid}/SESSION_HANDOFF.md' if iid else
              f'05-implementation/{wid}/SESSION_HANDOFF.md' if wid else 'SESSION_HANDOFF.md')
 name='START_'+stage+('_COORDINATOR' if args.coordinator else '')+('_'+iid if iid else '')+('_'+wid if wid else '')+'.md'
 path=ws/'launch'/name
 msg=f'''# MANUAL SESSION START: {stage} — {role}

This file is an instruction document. NEVER automatically start the next stage. It is NOT an automated task launch or stage approval.

- role: **{role}**
- project_id: `{state['project_id']}`
- local repository (PRIMARY source): `{source}`
- sidecar (artifacts): `{ws}`
- framework: `{ROOT}`
- stage: `{stage}`
- investigation_id: `{iid or 'N/A'}`
- work_package_id: `{wid or 'N/A'}`
- recorded source fingerprint: `{state['code_baseline']['fingerprint']}`
- current local fingerprint: `{current['fingerprint']}`
- recorded commit: `{state['code_baseline']['commit']}`
- owner intent: `{state['intent_baseline'].get('version') or 'UNCONFIRMED'}` / `{state['intent_baseline']['approval_state']}`
- session handoff path: `{ws/rel_handoff}`
- local policy file: `{ws/'state/project-policy.json'}`

## BLOCKERS AND WARNINGS
{chr(10).join('- '+x for x in blockers+warnings) if blockers or warnings else '- None identified by mechanical pre-check; this does NOT establish phase readiness.'}

## MANDATORY BEFORE WORK

1. Confirm local repo + sidecar ID, run unified check, and inspect current staged/unstaged/untracked source. Never default to GitHub/remote as the primary reference. External remote context is optional and requires explicit user direction.
2. Read `{ROOT}/common/00_CANONICAL_CONTRACT.md` plus `common/03_SESSION_AND_HANDOFF_PROTOCOL.md`, `common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md`, `common/05_GATE_AND_AUTHORITY.md`, and `common/07_SOURCE_BASELINE_AND_DRIFT.md` plus `common/08_DATA_DICTIONARY.md`.
3. Read `{ROOT}/orchestrator/MASTER_ORCHESTRATOR.md` and `{ROOT}/phases/{PHASE_FILES[stage]}`. Read project state, ledger, summary handoff, accepted snapshot manifest-listed documents, related evidence and scope-specific reports; do NOT ingest every historical document by default.
4. Explicitly state your ROLE ({role}), scope, exact source and intent baselines, coverage gaps, and allowed write paths. Follow active local project/user policy for model and sub-agent concurrency. No automatic next stage.
5. {('Coordinate assigned investigations; only coordinate, validate and merge after verifying inputs. Never write investigator dossier as coordinator.' if role=='COORDINATOR' and stage=='02' else 'Coordinate approved WPs; never begin implementation automatically.' if role=='COORDINATOR' and stage=='05' else f'Work ONLY on investigation `{iid}`; read/write `02-domain-audits/investigations/{iid}/` not root ledger.' if iid else f'Work ONLY on approved WP `{wid}`; report via `05-implementation/{wid}/` and only edit authorized source scope.' if wid else 'Perform selected phase only. Do not change project source unless separately approved Phase5 scope.')}
6. Persist short session checkpoints with exact source/intent IDs and artifact references. Session completion is NOT stage completion; stages and owner approvals require separate gate evidence.
7. At end update `{ws/rel_handoff}` (for scoped workers); coordinator alone updates common state/ledger and root handoff. Report next manual command instead of launching it.

## RELEVANT SCOPE
'''
 if iid:
  mp=ws/'01-system-xray/phase2/investigation-manifest.json'
  if mp.exists():
   entry=next((x for x in read_json(mp)['investigations'] if x['id']==iid),None)
   if entry:msg+='\n```json\n'+json.dumps(entry,indent=2,ensure_ascii=False)+'\n```\n'
 if wid:
  msg+=f'Approved WP path: `{ws/"04-engineering-blueprint/implementation-packages"/(wid+".md")}`\n'
 atom_bytes(path,msg.encode('utf-8'))
 print('PREPARED',path,'ROLE',role,'SOURCE',current['fingerprint'])
 if blockers:print('NOTICES/STOP CONDITIONS:',len(blockers));[print(' -',x) for x in blockers]
 print('No stage was started automatically. Manual copy-paste required; no gate approved.')

def freeze_txn_path(ws):return ws/'state/transactions/freeze-intent.json'

def cmd_recover_freeze(args):
 ws=Path(args.workspace).resolve();p=freeze_txn_path(ws)
 if not p.exists():print('NO PENDING FREEZE TRANSACTION');return
 journal=read_json(p);stateb=bytes.fromhex(journal['before_state_hex']);ledgerb=bytes.fromhex(journal['before_ledger_hex'])
 # Recovery defaults to safe rollback, never silently approves new baseline.
 dst=assert_inside(ws,journal['dest'])
 curstate=state_path(ws).read_bytes();curledger=ledger_path(ws).read_bytes()
 validstate={stateb,bytes.fromhex(journal['after_state_hex'])}
 validledger={ledgerb,bytes.fromhex(journal['after_ledger_hex'])}
 if curstate not in validstate or curledger not in validledger:
  error('Recovery conflict: state or ledger edited since interrupted transaction. Manual review; no overwrite.')
 atom_bytes(ledger_path(ws),ledgerb);atom_bytes(state_path(ws),stateb)
 if dst.exists():shutil.rmtree(dst)
 stage=ws/journal['stage']
 if stage.exists():shutil.rmtree(stage)
 p.unlink()
 print('RECOVERED: original state and ledger restored, partial snapshot removed; retry freeze-intent safely.')

def cmd_freeze(args):
 ws=Path(args.workspace).resolve()
 if freeze_txn_path(ws).exists():cmd_recover_freeze(argparse.Namespace(workspace=str(ws)))
 state=existing(ws);ledger=read_json(ledger_path(ws))
 # All validation before any writes.
 structural=schema_errors(state,'project-state.schema.json')+schema_errors(ledger,'project-ledger.schema.json')
 if not structural:structural=verify_ledger(ledger)+check_identity(ws,state,ledger)
 if structural:error('Cannot freeze inconsistent state/ledger: '+ '; '.join(structural[:6]))
 if args.approval_state not in ('PARTIAL','APPROVED'):error('Invalid approval_state')
 if not re.fullmatch(r'v\d+(?:\.\d+){0,2}',args.version):error('Invalid intent version')
 if not args.owner_approval_ref.strip():error('Explicit --owner-approval-ref required (reference, not proof of identity)')
 src=ws/'00-product-truth';rel=f'00-product-truth/accepted-baselines/intent-{args.version}'
 dst=ws/rel
 if dst.exists():
  ib=state['intent_baseline'];
  if ib.get('version')==args.version and ib.get('snapshot_path')==rel and ib.get('owner_approval_ref')==args.owner_approval_ref and ib.get('approval_state')==args.approval_state and not snapshot_integrity(ws,state,ledger):
   print('IDEMPOTENT: same intent version already committed and verified');return
  error('Existing baseline version conflicts. Choose a new version or recover transaction.')
 docs=sorted(p for p in src.rglob('*') if p.is_file() and 'accepted-baselines' not in p.relative_to(src).parts)
 if not docs:error('No product documents found to freeze')
 for d in docs:
  if d.is_symlink():error('Symlink in product documents is forbidden: '+str(d))
 # pre-flight syntax and IO rights
 if args.approval_state=='APPROVED' and not args.owner_approval_ref.strip():error('APPROVED requires owner approval ref')
 tmp=ws/'00-product-truth/accepted-baselines'/('.prepare-'+uuid.uuid4().hex)
 tmp.mkdir(parents=True)
 try:
  for file in docs:
   dest=tmp/file.relative_to(src);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,dest)
  files=[{'path':str(p.relative_to(tmp)),'sha256':sha_file(p)} for p in sorted(tmp.rglob('*')) if p.is_file()]
  manifest={'version':args.version,'project_id':state['project_id'],'source_id':state['source_id'],
            'owner_approval_ref':args.owner_approval_ref,'approval_state':args.approval_state,
            'created_at':utc(),'files':files}
  atom_json(tmp/'manifest.json',manifest)
  sh=sha_file(tmp/'manifest.json')
  newstate=json.loads(json.dumps(state));newledger=json.loads(json.dumps(ledger))
  newstate['intent_baseline']={'version':args.version,'approval_state':args.approval_state,
       'snapshot_path':rel,'sha256_manifest':sh,'owner_approval_ref':args.owner_approval_ref}
  newledger['intent_baseline']={'version':args.version,'approval_state':args.approval_state,
       'approved_by':args.owner_approval_ref,'approved_at':utc()}
  if schema_errors(newstate,'project-state.schema.json') or schema_errors(newledger,'project-ledger.schema.json'):
   error('Prepared state/ledger fail schema')
  stateb=state_path(ws).read_bytes();ledgerb=ledger_path(ws).read_bytes()
  journal={'version':'3.0','dest':rel,'stage':tmp.relative_to(ws).as_posix(),
      'before_state_hex':stateb.hex(),'before_ledger_hex':ledgerb.hex(),
      'after_state_hex':json_bytes(newstate).hex(),'after_ledger_hex':json_bytes(newledger).hex(),
      'started_at':utc()}
  atom_json(freeze_txn_path(ws),journal)
  os.replace(tmp,dst)
  if os.environ.get('PIPELINE_TEST_FAILPOINT')=='after_snapshot':error('SIMULATED CONTROLLED FAILURE after_snapshot')
  if os.environ.get('PIPELINE_TEST_FAILPOINT')=='crash_after_snapshot':raise SystemExit('SIMULATED CRASH after_snapshot')
  atom_json(ledger_path(ws),newledger)
  if os.environ.get('PIPELINE_TEST_FAILPOINT')=='after_ledger':error('SIMULATED CONTROLLED FAILURE after_ledger')
  if os.environ.get('PIPELINE_TEST_FAILPOINT')=='crash_after_ledger':raise SystemExit('SIMULATED CRASH after_ledger')
  atom_json(state_path(ws),newstate)
  freeze_txn_path(ws).unlink()
  print('INTENT FROZEN',dst,'approval',args.approval_state,'files',len(files))
 except Exception:
  # Controlled failure rolls back immediately. Unexpected process death leaves a recoverable journal.
  if freeze_txn_path(ws).exists():cmd_recover_freeze(argparse.Namespace(workspace=str(ws)))
  elif tmp.exists():shutil.rmtree(tmp)
  raise

def cmd_migrate(args):
 ws=Path(args.workspace).resolve();state=existing(ws)
 if state.get('schema_version')=='3.0':print('ALREADY V3');return
 if state.get('schema_version')!='2.0':error('Only V2 sidecars supported for migration')
 ledger=read_json(ledger_path(ws))
 if ledger.get('project_id')!=state.get('project_id'):error('V2 identity mismatch; refusing migration')
 backup=ws/'state/legacy-v2-backup'
 if backup.exists():error('Migration backup already exists; review before retry')
 backup.mkdir(parents=True)
 shutil.copyfile(state_path(ws),backup/'project-state-v2.json');shutil.copyfile(ledger_path(ws),backup/'project-ledger-v2.json')
 repo=Path(state['source_repo_path']).resolve();sid=source_id_for(repo)
 state['schema_version']='3.0';state['framework_version']='3.0';state['source_id']=sid
 m=source_scan(repo,state['project_id'],sid);state['code_baseline']=new_baseline(ws,state,m)
 ledger['schema_version']='3.0';ledger['source_id']=sid
 cb=state['code_baseline']
 ledger['code_baseline'].update({'source_id':sid,'fingerprint':cb['fingerprint'],'manifest_path':cb['manifest_path'],'mode':cb['mode'],'branch':cb['branch'],'commit':cb['commit']})
 lookup={0:'00A',1:'01',2:'02',3:'03',4:'04',5:'05',6:'06',7:'RELEASE'}
 for gate in ledger.get('gates',[]):
  f=lookup.get(gate.pop('from_phase',None));t=lookup.get(gate.pop('to_phase',None))
  gate['from_stage']=f or '00A';gate['to_stage']=t or '01'
  if (f,t) not in STAGE_TRANSITIONS:
   gate['outcome']='BLOCKED';gate['rationale']=gate.get('rationale','')+' [MIGRATION_REVIEW_REQUIRED: ambiguous legacy numeric stage transition]'
 for c in ledger.get('coverage',[]):
  c['stage']=lookup.get(c.get('stage'),'00A')
  old=c.get('status')
  c['discovery_status']='COMPLETE' if old=='COMPLETE' else 'PARTIAL' if old=='PARTIAL' else 'NOT_INSPECTED'
  c['review_status']='NOT_INSPECTED';c['verification_status']='NOT_INSPECTED';c['acceptance_status']='NOT_INSPECTED'
 for node in ledger.get('nodes',[]):
  node['entity_id']=node.get('entity_id') or node['id']
  node['snapshot_id']=node.get('snapshot_id') or 'legacy-unversioned'
 ib=state.get('intent_baseline',{})
 if ib.get('version'):
  ib['approval_state']='PARTIAL' # cannot vouch for V2 snapshot provenance or file-set
  ledger['intent_baseline']['approval_state']='PARTIAL'
  state['notes']='MIGRATED: legacy V2 intent snapshot requires owner re-approval/new freeze; historical snapshot preserved.'
 atom_json(ledger_path(ws),ledger);atom_json(state_path(ws),state)
 if not (ws/'state/project-policy.json').exists():
  atom_json(ws/'state/project-policy.json',{'version':'3.0','policy_source':'user-supplied; refresh on each new session',
   'max_helper_agents':3,'max_active_writers':1,'max_independent_reviews_per_deliverable':1,
   'helpers_may_delegate':False,'allow_automatic_stage_advance':False,
   'limits_are_upper_bounds_not_targets':True})
 print('MIGRATED from V2. Backups:',backup,'; historical intent PARTIAL pending owner review.')

def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True)
 def stage(name,fn):
  q=s.add_parser(name);q.set_defaults(fn=fn);return q
 q=stage('init',cmd_init);q.add_argument('--repo',required=True);q.add_argument('--workspace',required=True);q.add_argument('--name',required=True)
 q=stage('prepare',cmd_prepare);q.add_argument('--workspace',required=True);q.add_argument('--stage',choices=STAGES,required=True);q.add_argument('--investigation');q.add_argument('--work-package');q.add_argument('--coordinator',action='store_true')
 for name,fn in [('check',cmd_check),('status',cmd_status),('recover-freeze',cmd_recover_freeze),('migrate-v2',cmd_migrate)]:
  q=stage(name,fn);q.add_argument('--workspace',required=True)
 q=stage('snapshot-source',cmd_snapshot_source);q.add_argument('--workspace',required=True);q.add_argument('--reason',required=True)
 q=stage('freeze-intent',cmd_freeze);q.add_argument('--workspace',required=True);q.add_argument('--version',required=True);q.add_argument('--owner-approval-ref',required=True);q.add_argument('--approval-state',choices=['PARTIAL','APPROVED'],default='PARTIAL')
 args=p.parse_args()
 try:ret=args.fn(args);return ret if isinstance(ret,int) else 0
 except (RuntimeError,ValueError,OSError,KeyError,TypeError) as e:
  print('ERROR:',e,file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
