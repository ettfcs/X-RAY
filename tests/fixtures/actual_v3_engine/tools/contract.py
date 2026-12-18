#!/usr/bin/env python3
"""V3 shared validation, source snapshots, and atomic local file helpers.
Never sends repository content to a remote service; SHA256 file content digests only.
"""
from __future__ import annotations
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAGES = ['00A','01','00B','02','03','04','05','06']
STAGE_TRANSITIONS = list(zip(STAGES,STAGES[1:]))+[('06','RELEASE')]
STAGE_STATUS = ['NOT_STARTED','IN_PROGRESS','PARTIAL','COMPLETE','BLOCKED']
GATE_STATUS = ['UNASSESSED','PASS','CONDITIONAL','BLOCKED']
INV_STATUS = ['NOT_STARTED','IN_PROGRESS','PARTIAL','COMPLETED','BLOCKED']
SECRET_PATTERNS = ['.env','.env.*','*.pem','*.key','*.p12','*.pfx','id_rsa*','id_ed25519*','*.kdbx','*credentials*.json','*secret*.json']
FS_EXCLUDE = {'.git','.hg','.svn','.engineering','node_modules','.next','.venv','venv','__pycache__','dist','build','target','coverage','.cache'}

def utc(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def sha_bytes(data:bytes)->str: return hashlib.sha256(data).hexdigest()
def sha_file(path:pathlib.Path)->str:
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def json_bytes(obj:Any)->bytes: return (json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode('utf-8')
def atom_bytes(path:pathlib.Path, data:bytes):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=f'.{path.name}.',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:
   f.write(data);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
  dirfd=os.open(path.parent,os.O_RDONLY)
  try:os.fsync(dirfd)
  finally:os.close(dirfd)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def atom_json(path,obj):atom_bytes(path,json_bytes(obj))
def read_json(path):return json.loads(path.read_text(encoding='utf-8'))
def git(repo,*args):
 try:
  p=subprocess.run(['git','-C',str(repo),*args],capture_output=True,timeout=30)
  return p.stdout if p.returncode==0 else None
 except (FileNotFoundError,subprocess.TimeoutExpired):return None
def gt(repo,*args):
 res=git(repo,*args)
 return res.decode('utf-8','replace').strip() if res is not None else None

def is_sensitive(rel):
 return any(fnmatch.fnmatch(part.lower(),g) for part in pathlib.PurePosixPath(rel).parts for g in SECRET_PATTERNS)

def source_scan(repo:pathlib.Path, project_id:str, source_id:str):
 """Fingerprint actual local filesystem content including tracked changes and untracked nonignored files.
 Explicitly excluded secret and generated untracked folders are NOT a claim of complete filesystem capture.
 """
 repo=repo.resolve();head=gt(repo,'rev-parse','HEAD');branch=gt(repo,'branch','--show-current')
 raw=git(repo,'ls-files','--cached','--others','--exclude-standard','-z') if head else None
 mode='GIT_WORKTREE' if raw is not None else 'FILESYSTEM_SNAPSHOT'
 if raw is not None:
  names=set(os.fsdecode(p) for p in raw.split(b'\0') if p)
 else:
  names=set()
  for base,dirs,files in os.walk(repo,followlinks=False):
   dirs[:]=sorted(d for d in dirs if d not in FS_EXCLUDE and not d.endswith('.engineering'))
   bp=pathlib.Path(base)
   for f in files:names.add((bp/f).relative_to(repo).as_posix())
 entries=[];excluded=0;unreadable=[]
 for rel in sorted(names):
  path=repo/rel
  if is_sensitive(rel): excluded+=1;continue
  try:
   if not path.is_file() and not path.is_symlink():
    continue
   if path.is_symlink():
    val=os.readlink(path).encode('utf-8','surrogateescape')
    typ='symlink';content_hash=sha_bytes(val);size=len(val)
   else:
    typ='file';content_hash=sha_file(path);size=path.stat().st_size
   entries.append({'path':rel.replace('\\','/'),'type':typ,'sha256':content_hash,'bytes':size})
  except (OSError,ValueError) as exc:
   unreadable.append({'path':rel,'error':type(exc).__name__})
 payload={'version':'3.0','project_id':project_id,'source_id':source_id,'mode':mode,
          'repo_local_path':str(repo),'branch':branch,'commit':head,'files':entries,
          'excluded_sensitive_count':excluded,'unreadable':unreadable,
          'scope_note':'Local working tree, tracked staged/unstaged and nonignored untracked files; sensitive paths excluded; ignored files excluded in Git mode.'}
 fingerprint=sha_bytes(json.dumps(entries,sort_keys=True,separators=(',',':')).encode('utf-8'))
 payload['fingerprint']=fingerprint
 # status is descriptive only, not part of content fingerprint.
 if mode=='GIT_WORKTREE':
  status=git(repo,'status','--porcelain=v1','-z','--untracked-files=all') or b''
  desc=status.decode('utf-8','replace')
  pieces=[x for x in desc.split('\0') if x]
  payload['worktree_status']={'status_entries':len(pieces),'has_uncommitted_changes':bool(pieces)}
 else:payload['worktree_status']={'status_entries':None,'has_uncommitted_changes':None}
 return payload

def source_id_for(repo:pathlib.Path):return sha_bytes(str(repo.resolve()).encode())[:24]
def diff_source(baseline,current):
 left={x['path']:(x['type'],x['sha256']) for x in baseline.get('files',[])}
 right={x['path']:(x['type'],x['sha256']) for x in current.get('files',[])}
 return {'added':sorted(right.keys()-left.keys()),'deleted':sorted(left.keys()-right.keys()),
         'changed':sorted(k for k in right.keys()&left.keys() if right[k]!=left[k])}

def impacts(ws,changed,ledger,manifest=None):
 paths=set(changed['added']+changed['changed']+changed['deleted'])
 ev=[];inv=[]
 for x in ledger.get('evidence',[]):
  raw=x.get('source_paths',[])
  if not raw:
   raw=[r.removeprefix('file:').split('#')[0] for r in x.get('source_refs',[]) if isinstance(r,str) and r.startswith('file:')]
  if any(any(fnmatch.fnmatch(p,g) or p==g for p in paths) for g in raw):ev.append(x['id'])
 if manifest:
  for x in manifest.get('investigations',[]):
   if any(any(fnmatch.fnmatch(p,g) for p in paths) for g in x.get('path_globs',[])):inv.append(x['id'])
 return {'affected_evidence_ids':sorted(set(ev)),'affected_investigation_ids':sorted(set(inv)),
         'unmapped_change_count':len(paths) if not ev and not inv else None,
         'note':'Path associations indicate possible staleness; absent associations cannot prove evidence unaffected.'}

def schema_errors(obj, filename):
 try:
  from jsonschema import Draft202012Validator,FormatChecker
 except ImportError:
  return ['VALIDATION_UNAVAILABLE: jsonschema>=4.21 is REQUIRED. Run: python3 -m pip install -r requirements.txt']
 try:schema=read_json(ROOT/'schemas'/filename)
 except (OSError,ValueError) as e:return [f'schema read error {filename}: {e}']
 try:
  return [f'{list(e.absolute_path)}: {e.message}' for e in Draft202012Validator(schema,format_checker=FormatChecker()).iter_errors(obj)]
 except Exception as exc:return [f'validator exception: {type(exc).__name__}: {exc}']

def cycles(mapping,kind):
 errors=[];seen=set();active=[]
 def visit(node):
  if node in active:
   errors.append(f'{kind} dependency cycle: '+ ' -> '.join(active[active.index(node):]+[node]));return
  if node in seen:return
  active.append(node)
  for dep in mapping.get(node,[]):
   if dep not in mapping: errors.append(f'{kind} {node}: missing dependency {dep}')
   else:visit(dep)
  active.pop();seen.add(node)
 for k in mapping:visit(k)
 return errors

def verify_manifest(ws,manifest):
 errors=[]
 invs=manifest.get('investigations',[])
 ids=[x.get('id') for x in invs if isinstance(x,dict)]
 if len(ids)!=len(set(ids)):errors.append('duplicate investigation IDs')
 errors.extend(cycles({x['id']:x.get('depends_on',[]) for x in invs if isinstance(x,dict) and 'id' in x},'INV'))
 return errors

def verify_ledger(ledger):
 errors=[];groups=['nodes','relationships','flows','requirements','decisions','evidence','investigations','findings','work_packages','verifications','gates','unknowns']
 indices={group:{x.get('id') for x in ledger.get(group,[]) if isinstance(x,dict)} for group in groups}
 ids=[(g,x.get('id')) for g in groups for x in ledger.get(g,[]) if isinstance(x,dict)]
 if len(ids)!=len({x[1] for x in ids}):errors.append('duplicate canonical IDs')
 nodes=indices['nodes'];edges=indices['relationships']
 for x in ledger.get('nodes',[]):
  if x.get('parent_id') and x['parent_id'] not in nodes: errors.append(f'{x["id"]}: missing parent {x["parent_id"]}')
 for x in ledger.get('relationships',[]):
  for k in ['source_id','target_id']:
   if x.get(k) not in nodes:errors.append(f'{x.get("id")}: invalid {k} {x.get(k)}')
 for x in ledger.get('flows',[]):
  if x.get('entrypoint_id') and x['entrypoint_id'] not in nodes:errors.append(f'{x["id"]}: unknown entrypoint')
  for st in x.get('steps',[]):
   if st.get('node_id') not in nodes:errors.append(f'{x["id"]}: invalid step node {st.get("node_id")}')
   if st.get('edge_id') and st['edge_id'] not in edges:errors.append(f'{x["id"]}: invalid step edge')
 ref_fields={'evidence_ids':'evidence','requirement_ids':'requirements','related_requirement_ids':'requirements',
  'related_node_ids':'nodes','scope_node_ids':'nodes','node_ids':'nodes',
  'finding_ids':'findings','work_package_ids':'work_packages','related_flow_ids':'flows','flow_ids':'flows',
  'affected_flows':'flows','depends_on':None}
 for g in groups:
  for x in ledger.get(g,[]):
   for field,target in ref_fields.items():
    if field not in x or (field=='depends_on' and g not in ['work_packages','investigations']):continue
    refs=x.get(field,[])
    if not isinstance(refs,list):continue
    tidx=indices[g if field=='depends_on' else target]
    for ref in refs:
     if ref not in tidx:errors.append(f'{x.get("id")}: {field} target missing: {ref}')
 for g in ['requirements','decisions']:
  chains={x['id']:x.get('superseded_by') for x in ledger.get(g,[]) if 'id' in x}
  for source,target in chains.items():
   if target and target not in chains:errors.append(f'{g} {source}: superseded_by {target} missing or wrong type')
   if target and next((x for x in ledger[g] if x.get('id')==source),{}).get('status')!='SUPERSEDED':
    errors.append(f'{g} {source}: superseded_by set but status is not SUPERSEDED')
  errors.extend(cycles({k:([v] if v else []) for k,v in chains.items()},f'{g} supersession'))
 for g in ['requirements','decisions']:
  for x in ledger.get(g,[]):
   if x.get('status')=='ACCEPTED' and not x.get('approved_by'):errors.append(f'{x.get("id")}: owner approval ref missing')
 errors.extend(cycles({x['id']:x.get('depends_on',[]) for x in ledger.get('work_packages',[]) if 'id' in x},'WP'))
 errors.extend(cycles({x['id']:x.get('depends_on',[]) for x in ledger.get('investigations',[]) if 'id' in x},'INV'))
 for x in ledger.get('coverage',[]):
  for ref in x.get('evidence_ids',[]):
   if ref not in indices['evidence']:errors.append(f'coverage {x.get("scope_id")}: unknown evidence {ref}')
 for x in ledger.get('work_packages',[]):
  if x.get('status') in ['APPROVED','IN_PROGRESS','DONE'] and not x.get('approved_by'):errors.append(f'{x["id"]}: approved WP missing approval ref')
 for x in ledger.get('gates',[]):
  pair=(x.get('from_stage'),x.get('to_stage'))
  if pair not in STAGE_TRANSITIONS:errors.append(f'{x.get("id")}: invalid stage transition {pair}')
 return errors


def verify_source_baseline(ws,state,ledger):
 """Detect swapped or corrupt saved source snapshot without reading source secrets."""
 errors=[];cb=state.get('code_baseline',{})
 try:
  mf=(ws/cb['manifest_path']).resolve()
  if not mf.is_relative_to(ws.resolve()):return ['source manifest escapes workspace']
  stored=read_json(mf)
  for field,actual in [('project_id',state.get('project_id')),('source_id',state.get('source_id')),
                       ('fingerprint',cb.get('fingerprint'))]:
   if stored.get(field)!=actual:errors.append('saved source manifest '+field+' mismatch')
  entries=stored.get('files',[])
  computed=sha_bytes(json.dumps(entries,sort_keys=True,separators=(',',':')).encode('utf-8'))
  if computed!=cb.get('fingerprint'):errors.append('saved source manifest fingerprint invalid')
  if stored.get('commit')!=cb.get('commit'):errors.append('saved source manifest commit mismatch')
  if stored.get('mode')!=cb.get('mode'):errors.append('saved source manifest mode mismatch')
 except (ValueError,OSError,TypeError,KeyError) as exc:errors.append('saved source manifest unreadable or malformed: '+str(exc))
 return errors

def snapshot_integrity(ws,state,ledger):
 errors=[]
 ib=state.get('intent_baseline',{})
 if ib.get('version') is None:return errors
 if ib.get('approval_state')!=ledger.get('intent_baseline',{}).get('approval_state'):errors.append('state/ledger intent approval_state mismatch')
 if ib.get('version')!=ledger.get('intent_baseline',{}).get('version'):errors.append('state/ledger intent version mismatch')
 snaprel=ib.get('snapshot_path')
 if not isinstance(snaprel,str):return ['snapshot path missing']
 snap=(ws/snaprel).resolve()
 if not snap.is_relative_to(ws.resolve()):return ['snapshot escapes workspace']
 if not snap.is_dir():return ['snapshot directory missing']
 mf=snap/'manifest.json'
 if not mf.is_file():return ['snapshot manifest missing']
 if sha_file(mf)!=ib.get('sha256_manifest'):errors.append('snapshot manifest SHA changed')
 try:meta=read_json(mf)
 except (ValueError,OSError):return errors+['snapshot manifest malformed']
 if meta.get('project_id')!=state.get('project_id'):errors.append('snapshot project_id mismatch')
 if meta.get('source_id')!=state.get('source_id'):errors.append('snapshot source_id mismatch')
 if meta.get('version')!=ib.get('version'):errors.append('snapshot intent version mismatch')
 if meta.get('approval_state')!=ib.get('approval_state'):errors.append('snapshot approval_state mismatch')
 expected={x.get('path'):x.get('sha256') for x in meta.get('files',[]) if isinstance(x,dict)}
 actual={str(p.relative_to(snap)) for p in snap.rglob('*') if p.is_file() and not p.is_symlink()}-{'manifest.json'}
 if actual!=set(expected):
  errors.append(f'snapshot file-set mismatch added={sorted(actual-set(expected))} removed={sorted(set(expected)-actual)}')
 for path,digest in expected.items():
  pp=(snap/path).resolve()
  if not pp.is_relative_to(snap) or not pp.is_file() or pp.is_symlink():errors.append('invalid snapshot document '+str(path));continue
  if sha_file(pp)!=digest:errors.append('snapshot document hash changed '+str(path))
 return errors
