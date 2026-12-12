"""Run explicitly trusted checks; command success is not criterion acceptance."""
import subprocess
from pathlib import Path
from .conformance import load
from .execution import valid_case_ids, outcome
from .versioning import artifact, canonical
from .quality_gate import checkout_snapshot
from .quality_specification import need

def write(root,name,value):
    p=root/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(canonical(value)+b'\n')
    return name

def run_check(root,out,name,args,env,suite=None,expected_count=None):
    stdout=name+'.stdout.log';stderr=name+'.stderr.log'
    row={'id':name,'command':args,'status':'ERROR','returncode':None}
    try:
        p=subprocess.run(args,cwd=root,env=env,capture_output=True,timeout=180)
        row['returncode']=p.returncode
        (out/stdout).write_bytes(p.stdout);(out/stderr).write_bytes(p.stderr)
        row['status']='PASS' if p.returncode==0 else 'FAIL'
        if suite:
            raw=load(out/suite)
            counts,ids=raw['counts'],raw['case_ids']
            row.update(counts=counts,case_ids=ids)
            row['status']=outcome(counts,p.returncode) if valid_case_ids(ids,counts) else 'ERROR'
            if row['status']=='PASS' and (counts['tests']!=expected_count or any(counts[k] for k in counts if k!='tests')):
                row['status']='FAIL'
    except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired) as exc:
        row['status']='ERROR';row['reason']=type(exc).__name__+': '+str(exc)
        if not (out/stdout).exists(): (out/stdout).write_bytes(b'')
        if not (out/stderr).exists(): (out/stderr).write_bytes(b'')
    row['logs']=[artifact(out,stdout),artifact(out,stderr)]
    if suite and (out/suite).is_file(): row['structured_result']=artifact(out,suite)
    return row


def run_checks(root, out, specs, env, inspector_prefixes, *, trusted=False):
    need(trusted is True, 'Explicit trusted checkout execution required')
    root, out = Path(root).resolve(), Path(out).resolve()
    need(not out.is_relative_to(root) and not root.is_relative_to(out), 'Output must be disjoint from checkout')
    need(isinstance(specs,list) and bool(specs), 'No declared checks')
    names = [x[0] for x in specs]
    need(len(names)==len(set(names)) and all(isinstance(n,str) and n.isidentifier() for n in names), 'Invalid or duplicate check ID')
    for name, args, suite, count in specs:
        need(isinstance(args,list) and bool(args) and all(isinstance(x,str) for x in args), 'Invalid command')
        need(suite is None or (suite == name+'.json' and type(count) is int and count>0), 'Invalid suite binding')
    before = checkout_snapshot(root, inspector_prefixes)
    out.mkdir(parents=True, exist_ok=False)
    rows = [run_check(root,out,n,a,env,s,c) for n,a,s,c in specs]
    unchanged = before == checkout_snapshot(root, inspector_prefixes)
    report = {'checkout_sha':before[0],'tracked_inputs_unchanged':unchanged,'checks':rows,
        'status':'PASS' if unchanged and all(r['status']=='PASS' for r in rows) else 'FAIL',
        'criterion_status':'NOT_EVALUATED','gate_status':'NOT_EVALUATED'}
    write(out,'controller.json',report)
    return report
