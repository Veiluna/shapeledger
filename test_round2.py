import copy
import unittest

import shapeledger as s


def array_check(items, parent_rule=True):
    payload = s.inspection_demo()
    payload['profile'] = dict(s.profile_values([{'items': items}]), truncated=False, max_samples=None)
    rules = [dict(id='child', kind='allowed-types', path='$/k:items/i:*', types=['string', 'number'])]
    if parent_rule:
        rules.append(dict(id='parent', kind='allowed-types', path='$/k:items', types=['array']))
    return s.contract_check(payload, dict(schema='shapeledger.contract/1', rules=rules))


class ArrayEvidenceTests(unittest.TestCase):
    def test_known_parent_cannot_hide_child_failure_as_unknown(self):
        passed, failed, empty = array_check(['x']), array_check([None]), array_check([])
        self.assertEqual(s.compare_checks(passed, failed)['new_failures'], 1)
        bad = copy.deepcopy(failed)
        child = next(c for c in bad['checks'] if c['rule']['id'] == 'child')
        child['evidence'] = next(c['evidence'] for c in empty['checks'] if c['rule']['id'] == 'child')
        child['status'] = bad['status'] = 'unknown'
        with self.assertRaises(ValueError):
            s.compare_checks(passed, bad)

    def test_parent_histogram_matches_child_counts(self):
        failed = array_check([None, None])
        parent = next(c for c in failed['checks'] if c['rule']['id'] == 'parent')
        parent['evidence']['element_types'] = {'null': 1}
        with self.assertRaises(ValueError):
            s.validate_check(failed)

    def test_empty_arrays_and_absent_parent_rule_leave_child_unknown(self):
        for include_parent in (True, False):
            report = array_check([], include_parent)
            self.assertEqual(report['status'], 'unknown')
            self.assertEqual(s.compare_checks(report, report)['new_failures'], 0)
