"""Manage only two explicit integration files; preserve product and evidence."""
import json, re, subprocess
from pathlib import Path
from . import __version__
from .versioning import snapshot
from .quality_specification import need
from .conformance import load

REPOSITORY='HyungseonSong-plasma/devpolicy'
LOCK='devpolicy.lock.json'
WORKFLOW='.github/workflows/devpolicy.yml'
PROFILES={'trends'}
PACKAGE=Path(__file__).resolve().parent

def package_sha256():
    return snapshot(PACKAGE)['sha256']

def target_root(target):
    root=Path(target).resolve()
    top=subprocess.run(['git','rev-parse','--show-toplevel'],cwd=root,check=True,capture_output=True,text=True).stdout.strip()
    need(Path(top).resolve()==root,'Target must be a Git repository root')
    return root

def path(root,name):
    p=root/name
    need(not any(x.is_symlink() for x in (p,*p.parents) if x!=root and x.is_relative_to(root)), 'Unsafe integration path')
    return p

def validate_lock(lock):
    need(isinstance(lock,dict) and set(lock)=={'schema_version','repository','commit','version','package_sha256','profile','mode','product_tests'},'Invalid lock fields')
    need(lock['schema_version']=='1.0' and lock['repository']==REPOSITORY and lock['mode']=='CANDIDATE' and lock['profile'] in PROFILES,'Unsupported lock')
    need(isinstance(lock['commit'],str) and re.fullmatch('[0-9a-f]{40}',lock['commit']),'Full commit pin required')
    need(isinstance(lock['package_sha256'],str) and re.fullmatch('[0-9a-f]{64}',lock['package_sha256']),'Invalid package fingerprint')
    need(isinstance(lock['version'],str) and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',lock['version']),'Invalid version')
    need(type(lock['product_tests']) is int and lock['product_tests']>0,'Positive test count required')
    return lock

def lock_for(profile,commit,product_tests):
    return validate_lock({'schema_version':'1.0','repository':REPOSITORY,'commit':commit,'version':__version__,
        'package_sha256':package_sha256(),'profile':profile,'mode':'CANDIDATE','product_tests':product_tests})

def workflow(lock):
    validate_lock(lock)
    pin=lock['commit']
    return f"""# Managed by devpolicy; detach refuses modified files.
name: DevPolicy
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
jobs:
  verify:
    uses: {REPOSITORY}/.github/workflows/project-verification.yml@{pin}
    with:
      devpolicy_commit: {pin}
"""

def lock_bytes(lock):
    return (json.dumps(lock,sort_keys=True,indent=2)+'\n').encode()

def managed(root):
    lp,wp=path(root,LOCK),path(root,WORKFLOW)
    if not lp.exists() and not wp.exists(): return None
    need(lp.is_file() and wp.is_file(),'Partial attachment; inspect manually')
    lock=validate_lock(load(lp))
    need(lp.read_bytes()==lock_bytes(lock),'Modified lock; inspect manually')
    need(wp.read_bytes()==workflow(lock).encode(),'Modified workflow; inspect manually')
    return lock

def attach(target,profile,commit,product_tests):
    root=target_root(target)
    new=lock_for(profile,commit,product_tests)
    prior=managed(root)
    if prior:
        need(prior==new,'Already attached; use update explicitly')
        return prior
    lp,wp=path(root,LOCK),path(root,WORKFLOW)
    wp.parent.mkdir(parents=True,exist_ok=True)
    with lp.open('xb') as f: f.write(lock_bytes(new))
    try:
        with wp.open('xb') as f: f.write(workflow(new).encode())
    except Exception:
        lp.unlink()
        raise
    return new

def detach(target):
    root=target_root(target)
    old=managed(root)
    if old is None: return False
    lp,wp=path(root,LOCK),path(root,WORKFLOW)
    wp.unlink()
    try: lp.unlink()
    except Exception:
        with wp.open('xb') as f: f.write(workflow(old).encode())
        raise
    return True

def update(target,commit,product_tests=None):
    root=target_root(target)
    old=managed(root)
    need(old is not None,'Not attached')
    new=lock_for(old['profile'],commit,old['product_tests'] if product_tests is None else product_tests)
    lp,wp=path(root,LOCK),path(root,WORKFLOW)
    lp.write_bytes(lock_bytes(new))
    try: wp.write_bytes(workflow(new).encode())
    except Exception:
        lp.write_bytes(lock_bytes(old))
        raise
    return new

def status(target):
    lock=managed(target_root(target))
    sha=package_sha256()
    return {'attached':lock is not None,'lock':lock,'installed_version':__version__,
        'installed_sha256':sha,'matches':bool(lock and lock['version']==__version__ and lock['package_sha256']==sha)}

def verify_attachment(target):
    state=status(target)
    need(state['matches'],'Installed package does not match managed lock')
    return state['lock']
