"""Exact-site historical mutations on isolated package copies."""
import json, shutil, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ...lifecycle import PACKAGE
from ...conformance import load
from ...versioning import artifact, snapshot
from ...quality_specification import need

def classify(base, candidate, code, expected):
    if not isinstance(candidate,dict) or code not in (0,1): return 'INCONCLUSIVE',[]
    for key in ('plan_sha256','runner_sha256','policy_sha256'):
        if candidate[key]!=base[key]: return 'INCONCLUSIVE',[]
    def identities(r):
        return [(x['id'],x['criterion'],x['adapter'],x['kind'],x['fixture'],x['expected']) for x in r['rows']]
    if identities(base)!=identities(candidate) or any(r['classification']!='MATCH' for r in base['rows']): return 'INCONCLUSIVE',[]
    if any(r['classification']=='ERROR' for r in candidate['rows']): return 'INCONCLUSIVE',[]
    changed=[r['id'] for r in candidate['rows'] if r['classification']!='MATCH']
    if not changed and code==0: return 'SURVIVED',[]
    if code==1 and changed and set(expected)<=set(changed): return 'KILLED',changed
    return 'INCONCLUSIVE',changed

def execute(root,output):
    output.mkdir(parents=True,exist_ok=False)
    report=output/'report.json'
    p=subprocess.run([sys.executable,'-B','-m','devpolicy.profiles.trends.meta','--output',str(report)],
        cwd=root,capture_output=True,timeout=60)
    (output/'stdout.log').write_bytes(p.stdout);(output/'stderr.log').write_bytes(p.stderr)
    return (load(report) if report.is_file() else None),p.returncode

def campaign(output,root=PACKAGE):
    root=Path(root).resolve();output=Path(output).resolve()
    need(not output.is_relative_to(root) and not root.is_relative_to(output),'Disjoint evidence required')
    plan=load(root/'data/profiles/trends/mutation_plan.json')
    original=snapshot(root);mutants=plan['mutants']
    need(len(mutants)==7 and len({m['id'] for m in mutants})==7,'Mutation inventory drift')
    output.mkdir(parents=True,exist_ok=False)
    rows=[]
    with TemporaryDirectory() as temp:
        work=Path(temp);baseline_root=work/'baseline'
        shutil.copytree(root,baseline_root/'devpolicy',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        frozen=snapshot(baseline_root)
        baseline,rc=execute(baseline_root,output/'baseline')
        need(rc==0 and baseline and baseline['counts']['MATCH']==31 and snapshot(baseline_root)==frozen,'Clean baseline failed')
        cases={r['id'] for r in baseline['rows']}
        for m in mutants:
            need(m['id'].isalnum() and m['expected_cases'] and set(m['expected_cases'])<=cases,'Invalid mutant')
            original_ref=artifact(root,m['path'])
            target=work/m['id'];shutil.copytree(baseline_root,target)
            need(snapshot(target)==frozen,'Copy mismatch')
            p=target/'devpolicy'/m['path']
            raw=p.read_bytes();old=m['before'].encode();new=m['after'].encode()
            need(old and old!=new and raw.count(old)==1,'Mutation declaration mismatch '+m['id'])
            p.write_bytes(raw.replace(old,new,1));changed_snapshot=snapshot(target)
            try:
                report,rc=execute(target,output/m['id'])
                status,changed=classify(baseline,report,rc,m['expected_cases'])
                if snapshot(target)!=changed_snapshot: status='INCONCLUSIVE'
            except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired):
                status,changed,rc='INCONCLUSIVE',[],None
            rows.append({'id':m['id'],'path':m['path'],'original_sha256':original_ref['sha256'],
                'mutated_sha256':artifact(target/'devpolicy',m['path'])['sha256'],'expected_cases':m['expected_cases'],
                'observed_mismatches':changed,'returncode':rc,'result':status})
    need(snapshot(root)==original,'Original package changed')
    result={'scope':'seven historical preselected defects; not independent adequacy','baseline_matches':31,
        'mutants':rows,'counts':{k:sum(r['result']==k for r in rows) for k in ('KILLED','SURVIVED','INCONCLUSIVE')},
        'gate_status':'NOT_EVALUATED','package_sha256':original['sha256']}
    (output/'campaign.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    return result
