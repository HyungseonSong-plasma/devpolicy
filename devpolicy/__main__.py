"""DevPolicy CLI. Package installation is managed by pipx or pip."""
import argparse, json, sys
from pathlib import Path
from . import __version__
from .lifecycle import attach, detach, update, status, package_sha256

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version',action='version',version=__version__)
    sub=p.add_subparsers(dest='command',required=True)
    plan=sub.add_parser('plan')
    plan.add_argument('--profile',choices=['trends'],required=True)
    plan.add_argument('--revision',required=True)
    plan.add_argument('--scope',required=True)
    sub.add_parser('fingerprint')
    sub.add_parser('inventory')
    rp=sub.add_parser('report')
    rp.add_argument('mode',choices=['snapshot','delta','history','independence','roadmap'])
    rp.add_argument('inputs',type=Path,nargs='+')
    rp.add_argument('--workspace',type=Path)
    rp.add_argument('--output',type=Path,required=True)
    m=sub.add_parser('meta')
    m.add_argument('--output',type=Path,required=True)
    m.add_argument('--mutations',action='store_true')
    reg=sub.add_parser('regress')
    reg.add_argument('--target',type=Path,required=True)
    reg.add_argument('--output',type=Path,required=True)
    reg.add_argument('--python',type=Path,required=True)
    reg.add_argument('--kind',choices=['reader','corpus'],required=True)
    reg.add_argument('--corpus',type=Path)
    reg.add_argument('--fetch',action='store_true')
    reg.add_argument('--trusted',action='store_true')
    for name in ('init','status','detach','update','verify'):
        q=sub.add_parser(name)
        q.add_argument('--target',type=Path,default=Path.cwd())
        if name in ('init','update'):
            q.add_argument('--commit',required=True)
            q.add_argument('--product-tests',type=int,required=name=='init')
        if name=='init': q.add_argument('--profile',choices=['trends'],required=True)
        if name=='verify':
            q.add_argument('--output',type=Path,required=True)
            q.add_argument('--python',type=Path,required=True)
            q.add_argument('--revision',required=True)
            q.add_argument('--trusted',action='store_true')
    args=list(sys.argv[1:] if argv is None else argv)
    if args and args[0]=='--profile': args.insert(0,'plan')
    a=p.parse_args(args)
    if a.command=='report':
        from .lifecycle import report
        try:
            return report(a.mode,a.inputs,a.output,a.workspace)
        except (ValueError,TypeError,KeyError,OSError,SyntaxError) as exc:
            p.exit(2,f'report: {exc}\n')
    if a.command=='inventory':
        from .inventory import audit
        result=audit()
        print(json.dumps(result,sort_keys=True,indent=2))
        return int(result['status']!='PASS')
    if a.command=='meta':
        if a.mutations:
            from .profiles.trends.mutation import campaign
            result=campaign(a.output)
            ok=result['counts']['KILLED']==len(result['mutants'])
        else:
            from .profiles.trends.meta import run
            result=run()
            with a.output.open('x') as stream: json.dump(result,stream,sort_keys=True,indent=2)
            ok=result['counts']['MATCH']==len(result['rows'])
        print(json.dumps(result,sort_keys=True))
        return int(not ok)
    if a.command=='regress':
        from .profiles.trends.regression import verify
        return verify(a.target,a.output,a.python,a.kind,corpus=a.corpus,fetch=a.fetch,trusted=a.trusted)
    if a.command=='verify':
        from .profiles.trends.verification import verify
        return verify(a.target,a.output,a.python,a.revision,trusted=a.trusted)
    if a.command=='plan':
        from .profiles.trends.adapter import prepare
        result=prepare(a.revision,a.scope)
    elif a.command=='fingerprint': result={'version':__version__,'package_sha256':package_sha256()}
    elif a.command=='init': result=attach(a.target,a.profile,a.commit,a.product_tests)
    elif a.command=='status': result=status(a.target)
    elif a.command=='detach': result={'detached':detach(a.target)}
    elif a.command=='update': result=update(a.target,a.commit,a.product_tests)
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
