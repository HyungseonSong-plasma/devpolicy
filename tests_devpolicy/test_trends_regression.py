import tempfile, unittest
from pathlib import Path
from devpolicy.profiles.trends.regression import configuration, pin, aggregate, verify, corpus_inputs

class RegressionTests(unittest.TestCase):
    def test_inventory(self):
        c=configuration()
        self.assertEqual(len(set(c['reader']['case_ids'])),23)
        self.assertEqual(c['corpus']['papers'],7)
        self.assertFalse(c['corpus']['holdout'])
    def test_pin_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'data').write_text('changed')
            with self.assertRaises(ValueError): pin(p,'data','0'*40)
    def test_aggregate(self):
        row=dict(id='P001',pages=1,frozen_comparison='PASS',equation_hypotheses=1,table_hypotheses=2,figure_hypotheses=3,overlap_counts={},result_sha256='a',unused='ignore')
        self.assertEqual(aggregate([row]),[dict(id='P001',pages=1,frozen_comparison='PASS',equations=1,tables=2,figures=3,overlaps={},result_sha256='a')])
    def test_explicit_trust(self):
        with self.assertRaises(ValueError): verify('.', '/tmp/not-used', '/tmp/no-python', 'reader')
    def test_holdout_rejected(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'manifest.json').write_text(json.dumps({'papers':[['P','2101.00001.pdf','holdout',1,1,'0'*64]]}))
            with self.assertRaises(ValueError): corpus_inputs(root,{'corpus':{'manifest':'manifest.json','papers':1,'pages':1}},root)
