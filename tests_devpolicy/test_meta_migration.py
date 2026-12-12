import unittest
from devpolicy.inventory import audit
from devpolicy.profiles.trends.meta import run
class MetaMigrationTests(unittest.TestCase):
    def test_active_inventory(self):
        r=audit()
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(r['mapped'],14)
    def test_frozen_fault_plan(self):
        r=run()
        self.assertEqual(r['counts']['MATCH'],31, r['rows'])
        self.assertEqual(r['gate_status'],'NOT_EVALUATED')
