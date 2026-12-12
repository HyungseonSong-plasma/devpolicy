import copy, unittest, tempfile
from pathlib import Path
from devpolicy.conformance import load
from devpolicy.resolver import resolve, plan_all, legacy_reconstruction
from devpolicy.quality_specification import validate_plan
from devpolicy.profiles.trends.adapter import prepare, check_fixture
from devpolicy.quality_gate import evaluate
from devpolicy.controller import run_checks

ROOT=Path(__file__).resolve().parents[1]
class ResolverTests(unittest.TestCase):
    def setUp(self):
        self.common=load(ROOT/'devpolicy/data/common/quality.json')
        self.profile=load(ROOT/'devpolicy/data/profiles/trends/profile.json')
        self.inventory=load(ROOT/'devpolicy/data/profiles/trends/inventory.json')
    def resolve(self):
        return resolve(self.common,self.profile,self.inventory)
    def test_legacy_exact(self):
        old=load(ROOT/'knowledgeGraph/quality/cq_rev05b/quality_policy.json')
        self.assertEqual(old,legacy_reconstruction(self.common,self.profile,self.inventory))
    def test_deterministic(self):
        self.assertEqual(self.resolve(),self.resolve())
        self.assertEqual(len(self.resolve()['criteria']),22)
        self.assertTrue(all(x['required'] for x in self.resolve()['criteria']))
    def test_no_legacy_override(self):
        row=next(x for x in self.resolve()['criteria'] if x['id']=='QA-04-001')
        self.assertIn('protected inputs',row['acceptance'])
    def test_duplicate(self):
        self.profile['criteria'].append(copy.deepcopy(self.common['criteria'][0]))
        with self.assertRaises(ValueError): self.resolve()
    def test_binding_override(self):
        self.profile['bindings'][0]['required']=False
        with self.assertRaises(ValueError): self.resolve()
    def test_missing_binding(self):
        self.profile['bindings'].pop()
        with self.assertRaises(ValueError): self.resolve()
    def test_stale_profile(self):
        self.profile['extends']['version']=999
        with self.assertRaises(ValueError): self.resolve()
    def test_unknown_inspector(self):
        self.profile['bindings'][0]['inspector']='missing.py'
        with self.assertRaises(ValueError): self.resolve()
    def test_weakened_common(self):
        self.common['criteria'][0]['required']=False
        with self.assertRaises(ValueError): self.resolve()
    def test_domain_shadow(self):
        self.profile['domains'].append(self.common['domains'][0])
        with self.assertRaises(ValueError): self.resolve()
    def test_plan_all(self):
        p=self.resolve()
        plan=plan_all(p,'R1','test')
        validate_plan(plan,p,self.inventory)
        self.assertTrue(all(x['applicability']=='APPLICABLE' for x in plan['decisions']))
    def test_stale_plan(self):
        p=self.resolve()
        plan=plan_all(p,'R1','test')
        p['scope']='changed'
        with self.assertRaises(ValueError): validate_plan(plan,p,self.inventory)
    def test_trends_no_implicit_pass(self):
        r=prepare('R1','test')
        self.assertEqual(r['gate_status'],'NOT_EVALUATED')
        self.assertEqual(r['execution_status'],'NOT_EVALUATED')
        self.assertEqual({x['id'] for x in r['policy']['criteria'] if x['threshold']=='UNDEFINED'},
            {'QA-06-001','QA-06-002','QA-07-002'})
    def test_fixture_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises((ValueError,OSError)): check_fixture(Path(tmp),self.profile)
    def test_untrusted_execution(self):
        with self.assertRaises(ValueError): run_checks(ROOT,ROOT/'out',[],{},())
