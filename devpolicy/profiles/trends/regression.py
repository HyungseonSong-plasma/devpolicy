"""Frozen Reader and corpus reproduction, not independent scientific acceptance."""
import hashlib, json, re, subprocess, sys
from pathlib import Path
from .adapter import ROOT as DATA, INSPECTOR_PREFIXES
from ...conformance import load
from ...controller import run_checks, write
from ...execution import _CHILD, environment
from ...lifecycle import verify_attachment, target_root, PACKAGE
from ...quality_gate import checkout_snapshot
from ...quality_specification import need
from ...versioning import artifact, digest

def configuration():
    return load(DATA/'profiles/trends/regression.json')

def pin(root, name, expected):
    row=artifact(root,name)
    raw=(root/name).read_bytes()
    actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    need(actual==expected,'Frozen baseline mismatch: '+name)
    return row

def aggregate(rows):
    return [{'id':r['id'],'pages':r['pages'],'frozen_comparison':r['frozen_comparison'],
             'equations':r['equation_hypotheses'],'tables':r['table_hypotheses'],
             'figures':r['figure_hypotheses'],'overlaps':r['overlap_counts'],
             'result_sha256':r['result_sha256']} for r in rows]

def corpus_inputs(root, config, corpus, fetch=False):
    rows=load(root/config['corpus']['manifest'])['papers']
    need(len(rows)==config['corpus']['papers'] and sum(r[3] for r in rows)==config['corpus']['pages'],'Corpus scope drift')
    need(len({r[0] for r in rows})==len(rows) and len({r[1] for r in rows})==len(rows),'Duplicate corpus identity')
    if fetch: corpus.mkdir(parents=True,exist_ok=False)
    result=[]
    for ident,name,role,pages,size,sha in rows:
        need(role in ('regression','development') and re.fullmatch(r'[0-9]{4}\.[0-9]{4,5}(v[0-9]+)?\.pdf',name),'Unsafe or holdout corpus entry')
        if fetch:
            subprocess.run(['curl','--fail','--location','--retry','1','--max-time','45',
                'https://arxiv.org/pdf/'+name.removesuffix('.pdf'),'-o',str(corpus/name)],check=True)
        row=artifact(corpus,name)
        need(row['size']==size and row['sha256']==sha,'Frozen PDF mismatch: '+ident)
        result.append(row)
    return result

def verify(target, output, interpreter, kind, *, corpus=None, fetch=False, trusted=False):
    need(trusted is True,'Explicit trusted target required')
    root=target_root(target);out=Path(output).resolve()
    interpreter=Path(interpreter).absolute()
    need(interpreter.is_file(),'Verification interpreter missing')
    need(not any(x.is_relative_to(y) or y.is_relative_to(x) for x,y in ((root,out),(PACKAGE,root),(PACKAGE,out))),'Target/tool/evidence must be disjoint')
    lock=verify_attachment(root)
    config=configuration()
    prefixes=INSPECTOR_PREFIXES+('devpolicy.lock.json',)
    before=checkout_snapshot(root,prefixes)
    env_record=environment();env=dict(env_record['env'])
    env_record['child_python']={'path':str(interpreter),'sha256':digest(interpreter.resolve().read_bytes()),
        'version':subprocess.run([str(interpreter),'--version'],check=True,capture_output=True,text=True).stdout.strip()}
    env_record['child_distributions']=json.loads(subprocess.run([str(interpreter),'-I','-c',
        'import json,importlib.metadata as m; print(json.dumps(sorted((d.metadata["Name"],d.version) for d in m.distributions())))'],
        env=env,check=True,capture_output=True,text=True).stdout)
    if kind=='reader':
        need(corpus is None and not fetch,'Reader never consumes corpus')
        need(not any(p.is_file() for p in root.rglob('*.pdf')),'Reader checkout must contain no external PDFs')
        conf=config['reader'];names=conf['modules']
        pins=[pin(root,n,config['git_blob_pins'][n]) for n in [conf['requirements'],*[m.replace('.','/')+'.py' for m in names]]]
        specs=[('reader_tests',[str(interpreter),'-B','-c',_CHILD,json.dumps(['modules',names]),str(out/'reader_tests.json')],
            'reader_tests.json',len(conf['case_ids']))]
        fixtures=[]
    elif kind=='corpus':
        need(corpus is not None,'Explicit corpus directory required')
        corpus=Path(corpus).resolve()
        need(not any(x.is_relative_to(y) or y.is_relative_to(x) for x,y in ((root,corpus),(out,corpus),(PACKAGE,corpus))),'Corpus directory must be disjoint')
        conf=config['corpus']
        pins=[pin(root,n,config['git_blob_pins'][n]) for n in [conf['manifest'],conf['summary'],*conf['baselines']]]
        # The legacy Reader dependencies must not be present in the corpus environment.
        need(not any(n.lower()=='pypdf' for n,v in env_record['child_distributions']),'Legacy pypdf must be absent from corpus interpreter')
        fixtures=corpus_inputs(root,config,corpus,fetch)
        specs=[('corpus',[str(interpreter),'-B','-m','verification.scientific_object_probe',str(corpus),'--output',str(out/'corpus.json')],None,None)]
    else:
        raise ValueError('Unknown regression kind')
    result=run_checks(root,out,specs,env,prefixes,trusted=True)
    status=result['status'];reason=None;details={}
    if status=='PASS':
        if kind=='reader':
            actual=result['checks'][0]['case_ids']
            if actual!=config['reader']['case_ids']: status='FAIL';reason='Reader case identity drift'
            details={'count':len(actual),'exact_case_ids':actual==config['reader']['case_ids']}
        else:
            summary=aggregate(load(out/'corpus.json'))
            expected=load(root/config['corpus']['summary'])['rows']
            if summary!=expected: status='FAIL';reason='Frozen aggregate hash drift'
            if fixtures!=corpus_inputs(root,config,corpus): status='FAIL';reason='Corpus inputs changed'
            details={'papers':len(summary),'pages':sum(r['pages'] for r in summary),
                'equations':sum(r['equations'] for r in summary),'tables':sum(r['tables'] for r in summary),
                'figures':sum(r['figures'] for r in summary),'exact_aggregate':summary==expected}
            write(out,'aggregate.json',summary)
    need(before==checkout_snapshot(root,prefixes) and lock==verify_attachment(root),'Target or tool changed')
    if kind=='reader':
        need(not any(p.is_file() for p in root.rglob('*.pdf')),'Reader left PDF in checkout')
    write(out,'environment.json',env_record)
    report={'kind':kind,'status':status,'reason':reason,'target_sha':before[0],
        'devpolicy_commit':lock['commit'],'package_sha256':lock['package_sha256'],
        'frozen_baseline':pins,'fixtures':fixtures,'details':details,
        'criterion_status':'NOT_EVALUATED','gate_status':'NOT_EVALUATED','independent_review':'NOT_EVALUATED',
        'artifacts':[artifact(out,p.relative_to(out).as_posix()) for p in sorted(out.rglob('*')) if p.is_file()]}
    write(out,'summary.json',report)
    print(json.dumps(report,sort_keys=True))
    return int(status!='PASS')
