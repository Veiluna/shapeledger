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

    def test_max_missing(self):
        self.assertEqual(self.check({'id': 'max-missing', 'kind': 'max-missing', 'path': '$/k:optional', 'limit': 0})['status'],'fail')

    def test_max_nulls(self):
        self.assertEqual(self.check({'id': 'max-nulls', 'kind': 'max-nulls', 'path': '$/k:optional', 'limit': 0})['status'],'fail')

    def test_min_parents(self):
        self.assertEqual(self.check({'id': 'min-parents', 'kind': 'min-parents', 'path': '$/k:optional', 'limit': 4})['status'],'fail')

    def test_no_empty_arrays(self):
        self.assertEqual(self.check({'id': 'no-empty-arrays', 'kind': 'no-empty-arrays', 'path': '$/k:items'})['status'],'fail')

    def test_element_types(self):
        self.assertEqual(self.check({'id': 'element-types', 'kind': 'element-types', 'path': '$/k:items', 'types': ['string']})['status'],'fail')

    def test_forbidden(self):
        self.assertEqual(self.check({'id': 'forbidden', 'kind': 'forbidden', 'path': '$/k:optional'})['status'],'fail')

    def test_unknown_parent_stays_unknown(self):
        self.assertEqual(self.check(dict(id='x',kind='max-missing',path='$',limit=0))['status'],'unknown')

    def test_empty_array_elements_unknown(self):
        payload=s.inspection_demo();payload['profile']=dict(s.profile_values([{'items':[]}]),truncated=False,max_samples=None)
        self.assertEqual(self.check(dict(id='x',kind='element-types',path='$/k:items',types=['string']),payload)['status'],'unknown')

    def test_template_is_editable_valid_contract(self):
        product=s.inspection_demo();contract=s.contract_template(product)
        self.assertEqual(s.contract_check(product,contract)['status'],'pass')
