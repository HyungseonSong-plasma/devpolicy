"""Trends-specific paths and policy bindings. No automatic product execution."""
from pathlib import Path
from ...conformance import load
from ...resolver import resolve, plan_all
from ...versioning import artifact
from ...quality_specification import need
from .architecture import inspect

ROOT = Path(__file__).resolve().parents[3]
INVENTORY = 'knowledgeGraph/quality/cq_rev05d/inspector_inventory.json'
INSPECTOR_PREFIXES = ('code_quality/', 'knowledgeGraph/quality/', '.github/workflows/')
READER_MODULES = ('verification.test_reader_candidate','verification.test_render_candidate',
    'verification.test_graphics_candidate','verification.test_text_candidate','verification.test_text_grouping')

def load_policy(root=ROOT):
    root = Path(root)
    profile = load(root/'policy/profiles/trends/profile.json')
    inventory = load(root/INVENTORY)
    return resolve(load(root/'policy/common/quality.json'),profile,inventory), profile, inventory

def prepare(revision, scope, root=ROOT):
    policy, profile, inventory = load_policy(root)
    return {'policy':policy,'plan':plan_all(policy,revision,scope),'profile':profile,
            'inventory':inventory,'execution_status':'NOT_EVALUATED','gate_status':'NOT_EVALUATED'}

def check_fixture(target, profile):
    frozen = profile['settings']['fixture']
    actual = artifact(Path(target), frozen['path'])
    need(actual['sha256']==frozen['sha256'], 'Frozen fixture hash mismatch')
    return actual

def check_architecture(target):
    return inspect(Path(target))
