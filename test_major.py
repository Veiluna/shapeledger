import copy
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

    def test_real_check_regression_and_rule_change(self):
        report=s.check_diff_demo()
        self.assertEqual(report['new_failures'],1)
        self.assertIn('recovered',{r['transition'] for r in report['items']})
        payload=s.inspection_demo();contract=s.contract_demo()
        a=s.contract_check(payload,contract);b=copy.deepcopy(a)
        b['checks'][0]['rule']['types']=['null','string']
        b['checks'][0]['status']='pass'
        b['status']='fail'
        report=s.compare_checks(a,b)
        self.assertEqual(report['items'][0]['transition'],'rule_changed')

    def test_check_import_rejects_inconsistent_status_and_counters(self):
        report=s.contract_check(s.inspection_demo(),s.contract_demo())
        report['checks'][0]['status']='pass'
        with self.assertRaises(ValueError):s.validate_check(report)
        report=s.contract_check(s.inspection_demo(),s.contract_demo())
        report['checks'][0]['evidence']['observations']=-1
        with self.assertRaises(ValueError):s.validate_check(report)

    def test_check_label_mismatch_rejected(self):
        a=s.contract_check(s.inspection_demo(),s.contract_demo());b=copy.deepcopy(a);b['source']['label']='other'
        with self.assertRaises(ValueError):s.compare_checks(a,b)

    def test_membership(self):
        self.assertTrue({'rule_added','rule_removed'} <= {r['transition'] for r in s.check_diff_demo()['items']})

    def test_became_unknown(self):
        self.assertIn('became_unknown',{r['transition'] for r in s.check_diff_demo()['items']})

    def test_became_decidable(self):
        self.assertIn('became_decidable',{r['transition'] for r in s.check_diff_demo()['items']})

    def test_evidence_delta(self):
        row=next(r for r in s.check_diff_demo()['items'] if r['id']=='new-failure')
        self.assertEqual(row['evidence_deltas']['observations'],1)

    def test_by_path(self):
        self.assertTrue(s.check_diff_demo()['by_path'])

    def test_by_kind(self):
        self.assertTrue(s.check_diff_demo()['by_kind'])

    def test_sources(self):
        self.assertTrue(s.check_diff_demo()['sources'])

    def test_new_failure_gate_exposed(self):
        self.assertTrue(s.parser().parse_args(['check-diff','--demo','--fail-on-new']).fail_on_new)

    def test_markdown_escapes_identifiers(self):
        report=s.check_diff_demo();report['items'][0]['id']='a|<b>\n'
        text=s.render_check_markdown(report);self.assertNotIn('<b>',text);self.assertIn('New failures: 1',text)
