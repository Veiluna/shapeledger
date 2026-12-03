import unittest
import shapeledger as s

class MajorTests(unittest.TestCase):
    def check(self, rule, payload=None):
        return s.contract_check(payload or s.inspection_demo(), dict(schema='shapeledger.contract/1', rules=[rule]))['checks'][0]

    def test_strict_contract(self):
        for bad in [dict(schema='unknown',rules=[]),dict(schema='shapeledger.contract/1',rules=[dict(id='x',kind='allowed-types',path='$/bad',types=['string'])]),dict(schema='shapeledger.contract/1',rules=[dict(id='x',kind='allowed-types',path='$',types=['string'],payload='SECRET')])]:
            with self.assertRaises(ValueError):
                s.validate_contract(bad)

    def test_allowed_types(self):
        self.assertEqual(self.check(dict(id='a',kind='allowed-types',path='$/k:optional',types=['string']))['status'],'fail')
        self.assertEqual(self.check(dict(id='a',kind='allowed-types',path='$/k:unobserved',types=['string']))['status'],'unknown')
        self.assertNotIn('synthetic',str(s.contract_check(s.inspection_demo(),s.contract_demo())['checks']))

    def test_required(self):
        self.assertEqual(self.check({'id': 'required', 'kind': 'required', 'path': '$/k:absent'})['status'],'fail')

    def test_min_observations(self):
        self.assertEqual(self.check({'id': 'min-observations', 'kind': 'min-observations', 'path': '$/k:optional', 'limit': 3})['status'],'fail')
