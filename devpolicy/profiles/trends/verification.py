"""Candidate execution adapter; product environment separate from tool environment."""
import json, subprocess, sys
from pathlib import Path
from .adapter import prepare, check_fixture, INSPECTOR_PREFIXES
from ...controller import run_checks, write
from ...execution import _CHILD, environment
from ...quality_gate import evaluate, checkout_snapshot
from ...quality_specification import fingerprint, need
from ...versioning import artifact, digest
from ...lifecycle import verify_attachment, target_root, PACKAGE

def verify(target, output, product_python, revision, *, trusted=False):
    need(trusted is True,'Explicit trusted target required')
    ROOT=target_root(target)
    out=Path(output).resolve()
    product_python=Path(product_python).absolute()
    need(product_python.is_file(),'Product Python missing')
    need(not any(x.is_relative_to(y) or y.is_relative_to(x) for x,y in ((ROOT,out),(PACKAGE,ROOT),(PACKAGE,out))), 'Target, tool and evidence must be disjoint')
    lock=verify_attachment(ROOT)
    prepared=prepare(revision,'Candidate Trends product regression and static architecture only')
    policy,plan,inv=(prepared[k] for k in ('policy','plan','inventory'))
    fixture=check_fixture(ROOT,prepared['profile'])
    before=checkout_snapshot(ROOT,INSPECTOR_PREFIXES+('devpolicy.lock.json',))
    py=sys.executable
    env_record=environment()
    env=dict(env_record['env'])
    env['PYTHONPATH']=str(Path(__file__).resolve().parents[3])
    env_record['actual_child_env']=env
    env_record['product_python']={'path':str(product_python),'version':subprocess.run([str(product_python),'--version'],check=True,capture_output=True,text=True).stdout.strip(),'sha256':digest(product_python.resolve().read_bytes())}
    specs=[
        ('architecture',[py,'-B','-c','import json; from devpolicy.profiles.trends.adapter import check_architecture; r=check_architecture("."); print(json.dumps(r)); raise SystemExit(r["status"]!="PASS")'],None,None),
        ('product_tests',[str(product_python),'-B','-c',_CHILD,json.dumps(['discover',['tests']]),str(out/'product_tests.json')],'product_tests.json',lock['product_tests'])
    ]
    result=run_checks(ROOT,out,specs,env,INSPECTOR_PREFIXES+('devpolicy.lock.json',),trusted=True)
    if fixture!=check_fixture(ROOT,prepared['profile']) or before!=checkout_snapshot(ROOT,INSPECTOR_PREFIXES+('devpolicy.lock.json',)):
        raise RuntimeError('Input changed during execution')
    if lock!=verify_attachment(ROOT):
        raise RuntimeError('Verifier changed during execution')
    write(out,'resolved_policy.json',policy)
    write(out,'plan.json',plan)
    prefixes=INSPECTOR_PREFIXES+('devpolicy.lock.json',)
    manifests={
        'target_sha256':[r for r in before[1] if not r['path'].startswith(prefixes)],
        'inspector_sha256':{'devpolicy_commit':lock['commit'],'package_sha256':lock['package_sha256'],'target_bridge':[r for r in before[1] if r['path'].startswith(prefixes)]},
        'environment_sha256':env_record,
        'case_sha256':{'specs':specs,'actual_cases':[r.get('case_ids',[]) for r in result['checks']]},
        'fixture_sha256':[fixture]
    }
    bindings={k:write(out,k+'.json',v) for k,v in manifests.items()}
    context={k:artifact(out,v)['sha256'] for k,v in bindings.items()}
    context.update(policy_sha256=fingerprint(policy),plan_sha256=fingerprint(plan))
    # No criterion is accepted merely from command success or same-author testing.
    gate=evaluate(policy,inv,plan,context,[],bindings,out,[],None,'G5')
    write(out,'gate.json',gate)
    summary={'status':result['status'],'target_sha':before[0],'devpolicy_commit':lock['commit'],
        'policy_sha256':context['policy_sha256'],'profile':lock['profile'],'checks':[
            {'id':r['id'],'status':r['status'],'counts':r.get('counts')} for r in result['checks']],
        'gate_status':gate['status'],'independent_review':'NOT_EVALUATED',
        'adoption':'NOT_EVALUATED','excluded':['Reader regression','corpus regression','legacy meta-verification','independent review','scientific acceptance']}
    summary['artifacts']=[artifact(out,x.relative_to(out).as_posix()) for x in sorted(out.rglob('*')) if x.is_file()]
    write(out,'summary.json',summary)
    print(json.dumps(summary,sort_keys=True))
    return int(result['status']!='PASS' or gate['status']!='BLOCKED')

