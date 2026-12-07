import copy
import unittest
import shapeledger as s


class ReviewFixTests(unittest.TestCase):
    def report(self, values, rule=None):
        payload = s.inspection_demo()
        payload['profile'] = dict(s.profile_values(values), truncated=False, max_samples=None)
        return s.contract_check(payload, dict(schema='shapeledger.contract/1', rules=[rule or dict(id='x', kind='allowed-types', path='$/k:value', types=['string', 'number'])]))

    def test_equivalent_type_sets_preserve_new_failure_and_gate(self):
        a = self.report([{'value': 'old'}])
        rule = dict(id='x', kind='allowed-types', path='$/k:value', types=['number', 'string'])
        b = self.report([{'value': None}], rule)
        diff = s.compare_checks(a, b)
        self.assertEqual(diff['new_failures'], 1)
        self.assertEqual(diff['items'][0]['transition'], 'new_failure')
        element = dict(id='array', kind='element-types', path='$/k:value', types=['string', 'number'])
        a = self.report([{'value': ['old']}], element)
        element = dict(element, types=['number', 'string'])
        b = self.report([{'value': [None]}], element)
        self.assertEqual(s.compare_checks(a, b)['new_failures'], 1)

    def test_sampling_and_evidence_contradictions_are_rejected(self):
        valid = self.report([{'value': 'old'}, {'value': 'new'}])
        for kind in ('cap', 'zero-samples', 'truncated-int', 'root-parent', 'bool-samples', 'zero-cap-truncation', 'denominator', 'shard-cap'):
            bad = copy.deepcopy(valid)
            evidence = bad['checks'][0]['evidence']
            if kind == 'cap':
                bad['sampling']['max_samples'] = 1
            elif kind == 'zero-samples':
                bad['sampling']['samples'] = evidence['samples'] = 0
            elif kind == 'truncated-int':
                evidence['truncated'] = 0
            elif kind == 'root-parent':
                bad['checks'][0]['rule']['path'] = '$'
            elif kind == 'bool-samples':
                bad['sampling']['samples'] = evidence['samples'] = True
            elif kind == 'zero-cap-truncation':
                bad['sampling']['truncated'] = evidence['truncated'] = True
            elif kind == 'denominator':
                evidence['parent_objects'] = 3
                evidence['missing'] = 1
            else:
                bad['sampling']['max_samples'] = 2
                bad['source']['shards'].append('00000000000000000000000000000002')
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                s.validate_check(bad)

    def test_root_and_empty_evidence_are_valid_without_invented_denominators(self):
        root = self.report([{'value': 1}], dict(id='root', kind='allowed-types', path='$', types=['object']))
        s.validate_check(root)
        empty = self.report([], dict(id='root', kind='allowed-types', path='$', types=['object']))
        s.validate_check(empty)

    def test_array_element_multiplicity_cannot_be_less_than_nonempty_arrays(self):
        report = self.report([{'value': [1]}, {'value': [1]}], dict(id='array', kind='allowed-types', path='$/k:value', types=['array']))
        report['checks'][0]['evidence']['element_types'] = {'number': 1}
        with self.assertRaises(ValueError):
            s.validate_check(report)
