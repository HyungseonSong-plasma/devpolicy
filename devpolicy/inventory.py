"""Active package inventory; historical source is never loaded by this check."""
from pathlib import Path
from .conformance import load
from .versioning import artifact
from .quality_specification import need
from .lifecycle import PACKAGE

def audit(root=PACKAGE):
    root=Path(root).resolve()
    rows=load(root/'data/profiles/trends/migration.json')['entries']
    declared=[r['active'] for r in rows if r['active'] is not None]
    need(len(declared)==len(set(declared)),'Duplicate active mapping')
    # Explicit new infrastructure is not a legacy inspector.
    extra={'__init__.py','__main__.py','lifecycle.py','resolver.py','static_imports.py',
        'profiles/__init__.py','profiles/trends/__init__.py','profiles/trends/adapter.py',
        'profiles/trends/verification.py','profiles/trends/regression.py'}
    expected=set(declared)|extra
    actual={p.relative_to(root).as_posix() for p in root.rglob('*.py')}
    missing,unknown=sorted(expected-actual),sorted(actual-expected)
    return {'status':'PASS' if not missing and not unknown else 'FAIL',
        'mapped':len(declared),'historical_or_partial':len(rows)-len(declared),
        'missing':missing,'unknown':unknown,'files':[artifact(root,p) for p in sorted(actual)],
        'gate_status':'NOT_EVALUATED'}
