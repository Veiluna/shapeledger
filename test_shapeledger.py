"""Cumulative synthetic regression tests. Python 3.11+, no external packages."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import shapeledger as s

class ShapeledgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sequence = 0

    def write(self, text, suffix='.json'):
        self.sequence += 1
        path = self.root / (str(self.sequence) + suffix)
        path.write_text(text, encoding='utf-8')
        return path

    def cli(self, *args, input=None):
        return subprocess.run([sys.executable, '-B', str(Path(s.__file__).resolve()), *map(str, args)],
                              input=input, capture_output=True, text=True, encoding='utf-8',
                              env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUTF8': '1'})

    def run_input(self, text, suffix='.json'):
        path = self.write(text, suffix)
        return self.cli('compare', path, path)

    def test_01_root_and_privacy(self):
        p = s.profile_values([{"token": "PRIVATE_SENTINEL"}])
        self.assertEqual(p['samples'], 1)
        self.assertEqual(p['nodes']['$']['types'], {'object': 1})
        for raw in ('NaN', 'Infinity', '1e9999', '{"x":1,"x":2}'):
            result = self.run_input(raw)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(raw, result.stderr)
        result = self.run_input('{"token":"PRIVATE_SENTINEL"}')
        self.assertEqual(result.returncode, 0)
        self.assertNotIn('PRIVATE_SENTINEL', result.stdout + result.stderr)
        self.assertEqual(self.cli('--version').stdout.strip(), 'shapeledger ' + s.VERSION)

    def test_02_jsonl_lines(self):
        result = self.run_input('{}\n\nPRIVATE_SENTINEL\n', suffix='.jsonl')
        self.assertEqual(result.returncode, 2)
        self.assertIn('line 3', result.stderr)
        self.assertNotIn('PRIVATE_SENTINEL', result.stderr)
        path = self.write('{}\n\n[]\n', '.jsonl')
        self.assertEqual(s.load_samples(str(path))['samples'], 2)
        self.assertEqual(s.load_samples(str(self.write('', '.jsonl')))['samples'], 0)

    def test_03_nested_and_collision_safe_paths(self):
        nodes = s.profile_values([{'a/b': {'~': 1}, 'a': {'b': 2}, '': True}])['nodes']
        self.assertIn('$/k:a~1b/k:~0', nodes)
        self.assertIn('$/k:a/k:b', nodes)
        self.assertEqual(nodes['$/k:']['types'], {'boolean': 1})

    def test_04_arrays(self):
        nodes = s.profile_values([{'items': []}, {'items': [{'[]': 1}, 2]}])['nodes']
        self.assertEqual(nodes['$/k:items']['empty_arrays'], 1)
        self.assertEqual(nodes['$/k:items/i:*']['observations'], 2)
        self.assertIn('$/k:items/i:*/k:[]', nodes)
        self.assertNotIn('$/i:*', s.profile_values([[]])['nodes'])

    def test_05_parent_denominators(self):
        p = s.profile_values([{'outer': {'x': 1}}, {'outer': {}}, {}, {'outer': None}])
        node = p['nodes']['$/k:outer/k:x']
        self.assertEqual((node['parent_objects'], node['missing'], node['presence']), (2, 1, .5))
        p = s.profile_values([[{'x': 1}, {}]])
        self.assertEqual(p['nodes']['$/i:*/k:x']['parent_objects'], 2)

    def test_06_null_is_present(self):
        node = s.profile_values([{'x': None}, {}])['nodes']['$/k:x']
        self.assertEqual(node['nulls'], 1)
        self.assertEqual(node['missing'], 1)
        self.assertEqual(node['presence'], .5)

    def test_07_type_set(self):
        node = s.profile_values([{'x': True}, {'x': 1}, {'x': None}, {'x': []}])['nodes']['$/k:x']
        self.assertEqual(node['observed_types'], ['array', 'boolean', 'null', 'number'])

    def test_08_field_changes_need_observed_parent(self):
        result = s.compare(s.profile_values([{'a': 1}]), s.profile_values([{'b': 2}]))
        self.assertEqual({(c['kind'], c['path']) for c in result}, {('field_removed', '$/k:a'), ('field_added', '$/k:b')})
        changes = s.compare(s.profile_values([{'a': {'x': 1}}]), s.profile_values([{'a': None}]))
        self.assertFalse(any(c['kind'] == 'field_removed' for c in changes))
        self.assertEqual(s.compare(s.profile_values([{'x': 1}]), s.profile_values([])), [])

    def test_09_type_additions_and_removals(self):
        result = s.compare(s.profile_values([{'x': True}]), s.profile_values([{'x': 1}]))
        self.assertEqual({(c['kind'], c.get('type')) for c in result}, {('type_removed', 'boolean'), ('type_added', 'number')})

    def test_10_stable_json(self):
        a, b = self.write('{"b":2,"a":1}'), self.write('{"a":1,"b":2}')
        one = self.cli('compare', a, b, '--output', 'json')
        two = self.cli('compare', a, b, '--output', 'json')
        self.assertEqual(one.stdout, two.stdout)
        self.assertEqual(json.loads(one.stdout)['changes'], [])

    def test_11_markdown_escaping(self):
        result = self.cli('compare', self.write('{}'), self.write('{"a|b\\n[link](x)": 1}'), '--output', 'markdown')
        self.assertEqual(result.returncode, 0)
        self.assertIn('&#124;', result.stdout)
        self.assertNotIn('[link]', result.stdout)

    def test_12_stdin_one_side(self):
        path = self.write('{}')
        result = self.cli('compare', '-', path, input='{}')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.cli('compare', '-', '-', input='{}').returncode, 2)

    def test_13_include_prefix_boundary(self):
        a, b = s.profile_values([{}]), s.profile_values([{'x': 1, 'xy': 2}])
        self.assertEqual([c['path'] for c in s.compare(a, b, includes=['$/k:x'])], ['$/k:x'])
        result = self.cli('compare', self.write('{}'), self.write('{"x":1,"xy":2}'), '--include', '$/k:x', '--output', 'json')
        self.assertEqual([c['path'] for c in json.loads(result.stdout)['changes']], ['$/k:x'])

    def test_14_exclude_wins(self):
        a, b = s.profile_values([{}]), s.profile_values([{'x': 1, 'xy': 2}])
        self.assertEqual(s.compare(a, b, includes=['$'], excludes=['$']), [])
        self.assertEqual([c['path'] for c in s.compare(a, b, excludes=['$/k:x'])], ['$/k:xy'])

    def test_15_presence_threshold(self):
        a, b = s.profile_values([{'x': 1}, {}]), s.profile_values([{'x': 2}, {'x': 3}])
        self.assertEqual(len(s.compare(a, b, threshold=.49)), 1)
        self.assertEqual(s.compare(a, b, threshold=.5), [])
        self.assertEqual(self.cli('compare', self.write('{}'), self.write('{}'), '--presence-threshold', 'nan').returncode, 2)

    def test_16_ci_exit_codes(self):
        a, b = self.write('{}'), self.write('{"x":1}')
        self.assertEqual(self.cli('compare', a, b, '--fail-on', 'field_added').returncode, 1)
        self.assertEqual(self.cli('compare', a, b, '--fail-on', 'type_added').returncode, 0)
        self.assertEqual(self.cli('compare', self.root / 'missing', b, '--fail-on', 'field_added').returncode, 2)

    def test_17_value_free_baseline(self):
        source, target = self.write('{"x":"PRIVATE_SENTINEL"}'), self.root / 'base.json'
        result = self.cli('profile', source, '--label', 'api-v1', '--save', target)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(target.read_text())
        self.assertEqual(payload['label'], 'api-v1')
        self.assertEqual(payload['schema'], s.SCHEMA)
        self.assertNotIn('PRIVATE_SENTINEL', target.read_text())

    def test_18_baseline_comparison_validation(self):
        source, target = self.write('{"x":1}'), self.root / 'base.json'
        self.cli('profile', source, '--label', 'api', '--save', target)
        result = self.cli('compare', target, source, '--baseline', '--expect-label', 'api', '--output', 'json')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['changes'], [])
        self.assertEqual(self.cli('compare', target, source, '--baseline', '--expect-label', 'other').returncode, 2)
        payload = json.loads(target.read_text())
        payload['profile']['nodes']['$/k:x']['missing'] = 7
        target.write_text(json.dumps(payload))
        self.assertEqual(self.cli('compare', target, source, '--baseline', '--expect-label', 'api').returncode, 2)
        for value in ({'x': []}, {'x': [1, None]}, {'x': {'': True, '/~': 7}}):
            valid = s.export_profile(s.profile_values([value]), 'api')
            s.validate_baseline(valid, 'api')
        invalid = s.export_profile(s.profile_values([{'x': []}]), 'api')
        invalid['profile']['nodes']['$/k:x']['empty_arrays'] = 0
        with self.assertRaises(ValueError):
            s.validate_baseline(invalid, 'api')

    def test_19_merge_recounts_and_rejects_overlap(self):
        a = s.export_profile(s.profile_values([{'x': 1}]), 'api')
        b = s.export_profile(s.profile_values([{}]), 'api')
        result = s.merge_baselines([a, b], 'api')
        node = result['profile']['nodes']['$/k:x']
        self.assertEqual((node['parent_objects'], node['missing'], node['presence']), (2, 1, .5))
        self.assertEqual(result['profile']['samples'], 2)
        with self.assertRaises(ValueError):
            s.merge_baselines([a, a], 'api')
        b['schema'] = 'unknown'
        with self.assertRaises(ValueError):
            s.merge_baselines([a, b], 'api')
        first, second, merged = self.root / 'a.profile', self.root / 'b.profile', self.root / 'merged.profile'
        self.cli('profile', self.write('{"x":1}'), '--label', 'api', '--save', first)
        self.cli('profile', self.write('{}'), '--label', 'api', '--save', second)
        result = self.cli('merge', first, second, '--label', 'api', '--save', merged)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(merged.read_text())['profile']['nodes']['$/k:x']['missing'], 1)

    def test_20_sample_caps_and_disclosure(self):
        path = self.write('{}\n{}\nPRIVATE_SENTINEL\n', '.jsonl')
        result = self.cli('compare', path, path, '--max-samples', '2', '--output', 'json')
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        for side in ('before', 'after'):
            self.assertEqual(report[side]['samples'], 2)
            self.assertTrue(report[side]['truncated'])
        self.assertNotIn('PRIVATE_SENTINEL', result.stdout + result.stderr)
        exact = self.write('{}\n{}\n', '.jsonl')
        self.assertFalse(s.load_samples(str(exact), max_samples=2)['truncated'])
        target = self.root / 'limited.profile'
        self.assertEqual(self.cli('profile', path, '--label', 'api', '--save', target, '--max-samples', '1').returncode, 0)
        self.assertTrue(json.loads(target.read_text())['profile']['truncated'])
        invalid = json.loads(target.read_text())
        invalid['profile']['max_samples'] = 2
        with self.assertRaises(ValueError):
            s.validate_baseline(invalid, 'api')
        self.assertEqual(self.cli('compare', path, path, '--max-samples', '0').returncode, 2)

    def test_review_closed_stdout(self):
        code = "import os,sys,shapeledger as s; os.close(sys.stdout.fileno()); sys.exit(s.main(sys.argv[1:]))"
        path = self.write('{}')
        result = subprocess.run([sys.executable, '-B', '-c', code, 'compare', str(path), str(path)], capture_output=True, cwd=Path(s.__file__).parent)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertNotIn(b'Exception ignored', result.stderr)
        for flag in ('--version', '--help'):
            result = subprocess.run([sys.executable, '-B', '-c', code, flag], capture_output=True, cwd=Path(s.__file__).parent)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertNotIn(b'Exception ignored', result.stderr)


    def test_bom_before_blank_jsonl_line(self):
        path = self.root / 'bom.jsonl'
        path.write_bytes(b'\xef\xbb\xbf \t\r\n{}\n')
        self.assertEqual(s.load_samples(path)['samples'], 1)
        path.write_bytes(b'\n\xef\xbb\xbf{}\n')
        self.assertIn('line 2', self.cli('compare', path, path).stderr)

    def test_review_invalid_utf8_physical_line(self):
        path = self.root / 'invalid.jsonl'
        path.write_bytes(b'{}\n\n\xff\n')
        result = self.cli('compare', path, path)
        self.assertEqual(result.returncode, 2)
        self.assertIn('line 3', result.stderr)


    def test_markdown_bidi_controls_and_line_separators(self):
        controls = '\u061c\u200e\u200f\u2028\u2029\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069'
        result = self.cli('compare', self.write('{}'), self.write(json.dumps({controls: 1})), '--output', 'markdown')
        self.assertEqual(result.returncode, 0)
        for char in controls:
            self.assertNotIn(char, result.stdout)
            self.assertIn(format(ord(char), '04x'), result.stdout)

    def test_review_markdown_visible_and_encodable(self):
        before = self.write('{}')
        after = self.write(json.dumps({'a\x01\ud800\U0001f680': 1}))
        code = "import sys,shapeledger as s; sys.stdout.reconfigure(encoding='gbk'); sys.exit(s.main(sys.argv[1:]))"
        result = subprocess.run([sys.executable, '-B', '-c', code, 'compare', str(before), str(after), '--output', 'markdown'], capture_output=True, cwd=Path(s.__file__).parent)
        self.assertEqual(result.returncode, 0, result.stderr)
        rendered = result.stdout.decode('gbk')
        self.assertNotIn('\x01', rendered)
        self.assertIn('u0001', rendered)
        self.assertIn('ud800', rendered)
        self.assertIn('U0001f680', rendered)


    def test_stdin_bom_before_blank_jsonl_line(self):
        target = self.write('{}')
        result = subprocess.run([sys.executable, '-B', s.__file__, 'compare', '-', str(target),
                                 '--format', 'jsonl'], input=b'\xef\xbb\xbf\n{}\n', capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_review_stdin_utf8_bom_and_bad_bytes(self):
        target = self.write('{}')
        for data, expected in ((b'\xef\xbb\xbf{}', 0), (b'\xff', 2)):
            result = subprocess.run([sys.executable, '-B', str(Path(s.__file__).resolve()), 'compare', '-', str(target)], input=data, capture_output=True, env={**os.environ, 'PYTHONIOENCODING': 'cp1252'})
            self.assertEqual(result.returncode, expected, result.stderr)
        result = subprocess.run([sys.executable, '-B', str(Path(s.__file__).resolve()), 'compare', '-', str(target), '--format', 'jsonl'], input=b'{}\n\xff\n', capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b'line 2', result.stderr)


    def test_extreme_decimal_exponent(self):
        before = self.write('{}\n{"x": 1}\n', '.jsonl')
        after = self.write('{"x": 1}\n', '.jsonl')
        for target, changes in ((before, 0), (after, 1)):
            result = subprocess.run([sys.executable, '-B', s.__file__, 'compare', str(before),
                                     str(target), '--presence-threshold', '1e-100000000',
                                     '--output', 'json'], capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(json.loads(result.stdout)['changes']), changes)

    def test_review_exact_presence_threshold(self):
        a = s.profile_values([{'x': 1}] * 3 + [{}] * 2)
        b = s.profile_values([{'x': 1}] * 4 + [{}])
        self.assertEqual(s.compare(a, b, threshold=.2), [])
        self.assertEqual(len(s.compare(a, b, threshold=.19999999999999999)), 1)
        before = self.write('{}\n{}\n{"x":1}\n{"x":1}\n{"x":1}\n', '.jsonl')
        after = self.write('{}\n{"x":1}\n{"x":1}\n{"x":1}\n{"x":1}\n', '.jsonl')
        result = self.cli('compare', before, after, '--presence-threshold', '.2', '--output', 'json')
        self.assertEqual(json.loads(result.stdout)['changes'], [])


    def test_review_atomic_save_never_clobbers(self):
        source = self.write('{"source":1}')
        original = source.read_bytes()
        result = self.cli('profile', source, '--label', 'api', '--save', source)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(source.read_bytes(), original)
        alias = source.parent / '.' / source.name
        self.assertEqual(self.cli('profile', source, '--label', 'api', '--save', alias).returncode, 2)
        self.assertEqual(source.read_bytes(), original)
        existing = self.write('EXISTING_SYNTHETIC_DATA')
        self.assertEqual(self.cli('profile', source, '--label', 'api', '--save', existing).returncode, 2)
        self.assertEqual(existing.read_text(), 'EXISTING_SYNTHETIC_DATA')
        fresh = self.root / 'fresh.json'
        self.assertEqual(self.cli('profile', source, '--label', 'api', '--save', fresh).returncode, 0)
        self.assertFalse(list(self.root.glob('.shapeledger-*')))

    def test_review_existing_hardlink_is_not_overwritten(self):
        source, alias = self.write('{}'), self.root / 'hardlink.json'
        try:
            os.link(source, alias)
        except OSError:
            self.skipTest('OS sandbox does not permit creating hardlinks')
        self.assertEqual(self.cli('profile', source, '--label', 'api', '--save', alias).returncode, 2)
        self.assertEqual(source.read_bytes(), b'{}')


    def test_review_tilde_paths_and_baseline_stdin(self):
        valid = s.export_profile(s.profile_values([{'~1': 1}]), 'api')
        s.validate_baseline(valid, 'api')
        valid['profile']['nodes']['$/k:~~01'] = valid['profile']['nodes'].pop('$/k:~01')
        with self.assertRaises(ValueError):
            s.validate_baseline(valid, 'api')
        sample = self.write('{}')
        result = self.cli('compare', '-', sample, '--baseline', '--expect-label', 'api', input='{}')
        self.assertEqual(result.returncode, 2)
        self.assertIn('baseline stdin is not supported', result.stderr)


    def test_review_merge_save_preserves_inputs(self):
        source, baseline = self.write('{}'), self.root / 'base.json'
        self.assertEqual(self.cli('profile', source, '--label', 'api', '--save', baseline).returncode, 0)
        original = baseline.read_bytes()
        self.assertEqual(self.cli('merge', baseline, '--label', 'api', '--save', baseline).returncode, 2)
        self.assertEqual(baseline.read_bytes(), original)


    def test_multishard_baseline_cannot_retain_per_shard_cap(self):
        exports = [s.export_profile(s.profile_values([{}]), 'api') for _ in range(2)]
        merged = s.merge_baselines(exports, 'api')
        for truncated in (False, True):
            with self.subTest(truncated=truncated):
                merged['profile'].update(truncated=truncated, max_samples=2)
                with self.assertRaises(ValueError):
                    s.validate_baseline(merged, 'api')

    def test_review_cap_invalid_bytes_and_metadata(self):
        path = self.root / 'capped.jsonl'
        path.write_bytes(b'{}\n\xff\n')
        result = self.cli('compare', path, path, '--max-samples', '1', '--output', 'json')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)['before']['truncated'])
        bad = s.export_profile(s.profile_values([]), 'api')
        bad['profile'].update(truncated=True, max_samples=None)
        with self.assertRaises(ValueError):
            s.validate_baseline(bad, 'api')
        old = s.export_profile(s.profile_values([{}]), 'api')
        old['schema'] = 'shapeledger.profile/1'
        old['profile'].pop('truncated', None)
        old['profile'].pop('max_samples', None)
        s.validate_baseline(old, 'api')
        self.assertEqual(s.SCHEMA, 'shapeledger.profile/2')


    def saved(self, values, label='api'):
        payload = s.export_profile(s.profile_values(values), label)
        return self.write(json.dumps(payload)), payload

    def test_saved_baselines_compare_using_original_algorithm_and_gates(self):
        before_values = [{'outer': {'x': None}, 'keep': 1}, {'outer': {}}, {}]
        after_values = [{'outer': {'x': 'PRIVATE_SENTINEL'}, 'keep': 1}, {'outer': {'x': 2}}, {'outer': None}]
        before, left = self.saved(before_values)
        after, right = self.saved(after_values)
        result = self.cli('compare', before, after, '--against-baseline', '--expect-label', 'api', '--output', 'json')
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['changes'], s.compare(left['profile'], right['profile']))
        self.assertEqual(report['before'], left['profile'])
        self.assertEqual(report['after'], right['profile'])
        for side, payload in [('before', left), ('after', right)]:
            self.assertEqual(report['sources'][side], {'kind': 'baseline', 'schema': payload['schema'], 'label': 'api', 'shards': payload['shards']})
        self.assertNotIn('PRIVATE_SENTINEL', result.stdout + result.stderr)
        gated = self.cli('compare', before, after, '--against-baseline', '--expect-label', 'api', '--fail-on', 'type_removed', '--output', 'json')
        self.assertEqual(gated.returncode, 1, gated.stderr)
        filtered = self.cli('compare', before, after, '--against-baseline', '--expect-label', 'api', '--include', '$/k:outer/k:x', '--presence-threshold', '0.5', '--output', 'json')
        self.assertEqual(filtered.returncode, 0, filtered.stderr)
        self.assertEqual(json.loads(filtered.stdout)['changes'], s.compare(left['profile'], right['profile'], ['$/k:outer/k:x'], [], '0.5'))
        excluded = self.cli('compare', before, after, '--against-baseline', '--expect-label', 'api', '--exclude', '$', '--fail-on', 'type_removed', '--output', 'json')
        self.assertEqual(excluded.returncode, 0)
        self.assertEqual(json.loads(excluded.stdout)['changes'], [])

    def test_saved_baselines_validate_each_side_and_shared_label(self):
        before, _ = self.saved([{'x': 1}])
        after, right = self.saved([{'x': 'a'}])
        for side in ('before', 'after'):
            for mutation in ('label', 'counter', 'schema', 'extra'):
                bad = json.loads(json.dumps(right))
                if mutation == 'label': bad['label'] = 'other'
                if mutation == 'counter': bad['profile']['nodes']['$']['observations'] += 1
                if mutation == 'schema': bad['schema'] = 'unknown'
                if mutation == 'extra': bad['PRIVATE_SENTINEL'] = True
                path = self.write(json.dumps(bad))
                result = self.cli('compare', path if side == 'before' else before, path if side == 'after' else after, '--against-baseline', '--expect-label', 'api')
                self.assertEqual(result.returncode, 2, (side, mutation, result.stdout))
                self.assertEqual(result.stdout, '')
                self.assertNotIn('PRIVATE_SENTINEL', result.stderr)
        raw = self.write('{"x":1}')
        for left, right_path in ((raw, after), (before, raw)):
            self.assertEqual(self.cli('compare', left, right_path, '--against-baseline', '--expect-label', 'api').returncode, 2)
        for flags in ((), ('--expect-label', ''), ('--expect-label', 'other')):
            self.assertEqual(self.cli('compare', before, after, '--against-baseline', *flags).returncode, 2)
        self.assertEqual(self.cli('compare', before, after, '--against-baseline', '--baseline', '--expect-label', 'api').returncode, 0)
        for flags in (('--max-samples', '1'), ('--format', 'jsonl'), ('--format', 'json')):
            self.assertEqual(self.cli('compare', before, after, '--against-baseline', '--expect-label', 'api', *flags).returncode, 2)
        for left, right_path in (('-', after), (before, '-')):
            result = self.cli('compare', left, right_path, '--against-baseline', '--expect-label', 'api', input='{}')
            self.assertEqual(result.returncode, 2)
            self.assertIn('baseline stdin is not supported', result.stderr)

    def test_saved_baseline_provenance_truncation_and_unknowns_stay_on_their_side(self):
        legacy = s.export_profile(s.profile_values([{}]), 'api')
        legacy['schema'] = 'shapeledger.profile/1'
        legacy['profile'].pop('truncated', None)
        legacy['profile'].pop('max_samples', None)
        shard = s.export_profile(s.profile_values([{'x': None}]), 'api')
        shard['profile'].update(truncated=True, max_samples=1)
        extra = s.export_profile(s.profile_values([{}]), 'api')
        merged = s.merge_baselines([shard, extra], 'api')
        before, after = self.write(json.dumps(legacy)), self.write(json.dumps(merged))
        result = self.cli('compare', before, after, '--against-baseline', '--expect-label', 'api', '--output', 'json')
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertNotIn('truncated', report['before'])
        self.assertTrue(report['after']['truncated'])
        self.assertIsNone(report['after']['max_samples'])
        self.assertEqual(report['sources']['before']['shards'], legacy['shards'])
        self.assertEqual(report['sources']['after']['shards'], merged['shards'])
        self.assertNotIn('$/k:x', report['before']['nodes'])
        self.assertEqual(report['after']['nodes']['$/k:x']['presence'], 0.5)
        for output in ('text', 'markdown'):
            text = self.cli('compare', before, after, '--against-baseline', '--expect-label', 'api', '--output', output)
            self.assertEqual(text.returncode, 0)
            self.assertIn('Truncated: before=unknown, after=true', text.stdout)
        # Comparison of overlapping sources is valid; it must not merge or recount them.
        same = self.cli('compare', after, after, '--against-baseline', '--expect-label', 'api', '--output', 'json')
        self.assertEqual(same.returncode, 0)
        self.assertEqual(json.loads(same.stdout)['changes'], [])
        raw = self.write('{"x":1}')
        sample = self.cli('compare', before, raw, '--baseline', '--expect-label', 'api', '--output', 'json')
        self.assertEqual(sample.returncode, 0)
        self.assertNotIn('sources', json.loads(sample.stdout))


    def test_legacy_baseline_json_is_identical_for_independent_equivalent_exports(self):
        source = self.write('{"x":1,"keep":null}')
        targets = [self.root / 'first-baseline.json', self.root / 'second-baseline.json']
        for target in targets:
            exported = self.cli('profile', source, '--label', 'api', '--save', target)
            self.assertEqual(exported.returncode, 0, exported.stderr)
        first, second = [json.loads(target.read_text(encoding='utf-8')) for target in targets]
        self.assertNotEqual(first['shards'], second['shards'])
        reports = [self.cli('compare', target, source, '--baseline', '--expect-label', 'api', '--output', 'json') for target in targets]
        for report in reports:
            self.assertEqual(report.returncode, 0, report.stderr)
            self.assertNotIn('sources', json.loads(report.stdout))
        self.assertEqual(reports[0].stdout.encode('utf-8'), reports[1].stdout.encode('utf-8'))

if __name__ == '__main__':
    unittest.main()
