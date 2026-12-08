#!/usr/bin/env python3
"""Privacy-preserving structural comparison of local JSON samples."""
import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path
import tempfile
import uuid
from decimal import Decimal, InvalidOperation
from fractions import Fraction
VERSION = '3.49.0'
SCHEMA = 'shapeledger.profile/2'

def kind(value):
    if value is None:
        return 'null'
    if isinstance(value, bool):
        return 'boolean'
    if isinstance(value, (int, float)):
        return 'number'
    if isinstance(value, str):
        return 'string'
    if isinstance(value, dict):
        return 'object'
    return 'array'

def key_path(parent, key):
    """Typed JSON Pointer tokens distinguish object keys from array elements."""
    return parent + '/k:' + key.replace('~', '~0').replace('/', '~1')

def empty_profile():
    return {'samples': 0, 'nodes': {}}

def observe(profile, value, path='$', parent=None):
    nodes = profile['nodes']
    node = nodes.setdefault(path, {'observations': 0, 'types': {}})
    node['observations'] += 1
    observed_type = kind(value)
    node['types'][observed_type] = node['types'].get(observed_type, 0) + 1
    node['parent'] = parent
    node['nulls'] = node['types'].get('null', 0)
    if isinstance(value, dict):
        for key, child in value.items():
            observe(profile, child, key_path(path, key), path)
    if isinstance(value, list):
        node['empty_arrays'] = node.get('empty_arrays', 0) + int(not value)
        for child in value:
            observe(profile, child, path + '/i:*', None)

def finish(profile):
    for node in profile['nodes'].values():
        node['observed_types'] = sorted(node['types'])
    for node in profile['nodes'].values():
        parent = node.get('parent')
        if parent is not None:
            denominator = profile['nodes'][parent]['types'].get('object', 0)
            node['parent_objects'] = denominator
            node['missing'] = denominator - node['observations']
            node['presence'] = node['observations'] / denominator
    return profile

def profile_values(values):
    profile = empty_profile()
    for value in values:
        profile['samples'] += 1
        observe(profile, value)
    return finish(profile)

def reject_constant(_):
    raise ValueError('non-finite JSON number')

def reject_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON object key')
        result[key] = value
    return result

def decode(text):

    def finite_float(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError('non-finite JSON number')
        return parsed
    return json.loads(text, parse_constant=reject_constant, parse_float=finite_float, object_pairs_hook=reject_duplicates)

def read_samples(source, fmt='auto', max_samples=None):
    """Errors deliberately omit input fragments and exception messages."""
    stream = sys.stdin.buffer if source == '-' else None
    owned = stream is None
    try:
        if owned:
            stream = open(source, 'rb')
        if fmt == 'auto':
            fmt = 'jsonl' if str(source).lower().endswith(('.jsonl', '.ndjson')) else 'json'
        count = 0
        if fmt == 'jsonl':
            for line_number, raw in enumerate(stream, 1):
                if line_number == 1:
                    raw = raw.removeprefix(b'\xef\xbb\xbf')
                if not raw.strip():
                    continue
                if max_samples is not None and count >= max_samples:
                    yield ('truncated', True)
                    return
                try:
                    line = raw.decode('utf-8')
                    value = decode(line)
                except (ValueError, UnicodeError, RecursionError):
                    raise ValueError('invalid JSONL at line ' + str(line_number)) from None
                count += 1
                yield ('sample', value)
            return
        try:
            value = decode(stream.read().decode('utf-8-sig'))
        except (ValueError, UnicodeError, RecursionError):
            raise ValueError('invalid JSON document') from None
        yield ('sample', value)
    except (OSError, UnicodeError):
        raise ValueError('cannot read UTF-8 input') from None
    finally:
        if owned and stream is not None:
            stream.close()

def load_samples(source, fmt='auto', max_samples=None, *, on_sample=None):
    profile = empty_profile()
    profile['truncated'] = False
    profile['max_samples'] = max_samples
    for event, value in read_samples(source, fmt, max_samples):
        if event == 'sample':
            profile['samples'] += 1
            observe(profile, value)
            if on_sample is not None:
                on_sample(profile['samples'], value)
        if event == 'truncated':
            profile['truncated'] = True
    return finish(profile)

def selected(path, includes=(), excludes=()):

    def matches(prefix):
        return path == prefix or path.startswith(prefix + '/')
    if includes and (not any((matches(prefix) for prefix in includes))):
        return False
    if any((matches(prefix) for prefix in excludes)):
        return False
    return True

def exceeds_threshold(delta, threshold):
    """Compare exactly, bounding exponent expansion by input and counter sizes."""
    if not delta or not threshold:
        return bool(delta)
    if threshold.adjusted() < -delta.denominator.bit_length():
        return True
    return abs(delta) > Fraction(threshold)

def compare(before, after, includes=(), excludes=(), threshold=0.0):
    changes = []
    threshold = Decimal(str(threshold))
    left, right = (before['nodes'], after['nodes'])
    for path in sorted(set(left) | set(right)):
        if not selected(path, includes, excludes):
            continue
        a, b = (left.get(path), right.get(path))
        if a is None or b is None:
            existing = a if a is not None else b
            other = right if a is not None else left
            parent = existing.get('parent')
            if parent is not None and other.get(parent, {}).get('types', {}).get('object', 0):
                changes.append({'kind': 'field_removed' if a is not None else 'field_added', 'path': path})
            continue
        for name in sorted(set(a['types']) - set(b['types'])):
            changes.append({'kind': 'type_removed', 'path': path, 'type': name})
        for name in sorted(set(b['types']) - set(a['types'])):
            changes.append({'kind': 'type_added', 'path': path, 'type': name})
        if 'presence' in a and 'presence' in b:
            exact_delta = Fraction(b['observations'], b['parent_objects']) - Fraction(a['observations'], a['parent_objects'])
            if exceeds_threshold(exact_delta, threshold):
                changes.append({'kind': 'presence_changed', 'path': path, 'before': a['presence'], 'after': b['presence'], 'delta': float(exact_delta)})
    return changes

def export_profile(profile, label):
    profile = dict(profile)
    profile.setdefault('truncated', False)
    profile.setdefault('max_samples', None)
    return {'schema': SCHEMA, 'label': label, 'shards': [uuid.uuid4().hex], 'profile': profile}

def write_baseline(path, payload):
    """Publish an entire new file atomically; never replace existing data."""
    target = Path(path)
    if target.exists() or target.is_symlink():
        raise ValueError('refusing to overwrite existing output')
    encoded = json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + '\n'
    descriptor, temporary = tempfile.mkstemp(prefix='.shapeledger-', dir=target.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8', newline='\n') as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name == 'nt':
            os.rename(temporary, target)
        else:
            os.link(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

def load_baseline(path, expected_label):
    try:
        payload = decode(Path(path).read_text(encoding='utf-8'))
        validate_baseline(payload, expected_label)
        return payload
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        raise ValueError('invalid or incompatible baseline, label, or counters') from None

def validate_baseline(payload, expected_label):
    """Validate relationships instead of trusting imported counts or rates."""
    if set(payload) != {'schema', 'label', 'shards', 'profile'}:
        raise ValueError()
    supported_schemas = {SCHEMA}
    supported_schemas.add('shapeledger.profile/1')
    if payload['schema'] not in supported_schemas or payload['label'] != expected_label or (not isinstance(expected_label, str)) or (not expected_label):
        raise ValueError()
    shards = payload['shards']
    if not isinstance(shards, list) or not shards or any((not isinstance(s, str) or len(s) != 32 or any((c not in '0123456789abcdef' for c in s)) for s in shards)) or (len(set(shards)) != len(shards)):
        raise ValueError()
    profile = payload['profile']
    allowed_profile = {'samples', 'nodes'}
    if payload['schema'] == SCHEMA:
        allowed_profile |= {'truncated', 'max_samples'}
        if not {'truncated', 'max_samples'} <= set(profile):
            raise ValueError()
    if set(profile) - allowed_profile or not {'samples', 'nodes'} <= set(profile):
        raise ValueError()
    if type(profile['samples']) is not int or profile['samples'] < 0 or (not isinstance(profile['nodes'], dict)):
        raise ValueError()
    nodes = profile['nodes']
    if bool(nodes) != bool(profile['samples']) or (nodes and nodes.get('$', {}).get('observations') != profile['samples']):
        raise ValueError()
    for path, node in nodes.items():
        if not isinstance(path, str) or not isinstance(node, dict):
            raise ValueError()
        if set(node) - {'observations', 'types', 'observed_types', 'parent', 'nulls', 'empty_arrays', 'parent_objects', 'missing', 'presence'}:
            raise ValueError()
        if not {'observations', 'types', 'parent', 'nulls'} <= set(node):
            raise ValueError()
        if type(node['observations']) is not int or node['observations'] <= 0 or (not isinstance(node['types'], dict)) or (not node['types']):
            raise ValueError()
        if set(node['types']) - {'null', 'boolean', 'number', 'string', 'object', 'array'} or any((type(v) is not int or v <= 0 for v in node['types'].values())) or sum(node['types'].values()) != node['observations']:
            raise ValueError()
        if type(node['nulls']) is not int or node['nulls'] != node['types'].get('null', 0):
            raise ValueError()
        if node.get('observed_types') != sorted(node['types']):
            raise ValueError()
        if 'empty_arrays' in node and (type(node['empty_arrays']) is not int or not 0 <= node['empty_arrays'] <= node['types'].get('array', 0)):
            raise ValueError()
        if ('array' in node['types']) != ('empty_arrays' in node):
            raise ValueError()
        if 'array' in node['types']:
            nonempty_arrays = node['types']['array'] - node['empty_arrays']
            elements = nodes.get(path + '/i:*', {}).get('observations', 0)
            if type(elements) is not int or elements < nonempty_arrays or bool(elements) != bool(nonempty_arrays):
                raise ValueError()
        if path == '$':
            if node['parent'] is not None:
                raise ValueError()
        else:
            container, separator, token = path.rpartition('/')
            if not separator or container not in nodes:
                raise ValueError()
            if token == 'i:*':
                if node['parent'] is not None or not nodes[container]['types'].get('array', 0):
                    raise ValueError()
            elif token.startswith('k:'):
                encoded = token[2:]
                index = 0
                while index < len(encoded):
                    if encoded[index] == '~':
                        if index + 1 >= len(encoded) or encoded[index + 1] not in '01':
                            raise ValueError()
                        index += 2
                    else:
                        index += 1
                if node['parent'] != container:
                    raise ValueError()
            else:
                raise ValueError()
        parent = node['parent']
        if parent is not None:
            denominator = nodes[parent]['types'].get('object', 0)
            if denominator < node['observations'] or type(node.get('parent_objects')) is not int or node['parent_objects'] != denominator or (type(node.get('missing')) is not int) or (node['missing'] != denominator - node['observations']) or (type(node.get('presence')) not in (int, float)) or (node['presence'] != node['observations'] / denominator):
                raise ValueError()
        elif {'parent_objects', 'missing', 'presence'} & set(node):
            raise ValueError()
    if ('truncated' in profile) != ('max_samples' in profile):
        raise ValueError()
    if 'truncated' in profile and type(profile['truncated']) is not bool:
        raise ValueError()
    if 'max_samples' in profile and profile['max_samples'] is not None and (type(profile['max_samples']) is not int or profile['max_samples'] <= 0):
        raise ValueError()
    maximum = profile.get('max_samples')
    if len(shards) > 1 and maximum is not None:
        raise ValueError()
    if maximum is not None and (profile['samples'] > maximum or (profile.get('truncated') and profile['samples'] != maximum)):
        raise ValueError()
    if profile.get('truncated') and (profile['samples'] == 0 or (maximum is None and len(shards) < 2)):
        raise ValueError()

def merge_baselines(payloads, label):
    result = empty_profile()
    shards = []
    for payload in payloads:
        validate_baseline(payload, label)
        if set(shards) & set(payload['shards']):
            raise ValueError('duplicate or overlapping baseline shards')
        shards.extend(payload['shards'])
        source = payload['profile']
        result['samples'] += source['samples']
        for path, node in source['nodes'].items():
            target = result['nodes'].setdefault(path, {'observations': 0, 'types': {}, 'parent': node['parent'], 'nulls': 0})
            if target['parent'] != node['parent']:
                raise ValueError('incompatible node parents')
            target['observations'] += node['observations']
            target['nulls'] += node['nulls']
            for name, count in node['types'].items():
                target['types'][name] = target['types'].get(name, 0) + count
            if 'empty_arrays' in node:
                target['empty_arrays'] = target.get('empty_arrays', 0) + node['empty_arrays']
        result['truncated'] = result.get('truncated', False) or source.get('truncated', False)
        result['max_samples'] = source.get('max_samples') if len(payloads) == 1 else None
    return {'schema': SCHEMA, 'label': label, 'shards': sorted(shards), 'profile': finish(result)}

def markdown_cell(value):
    visible = []
    encoding = sys.stdout.encoding or 'utf-8'
    for char in str(value):
        point = ord(char)
        if point < 32 or 127 <= point <= 159 or 55296 <= point <= 57343 or (point in (1564, 8206, 8207)) or (8232 <= point <= 8238) or (8294 <= point <= 8297):
            visible.append('\\u' + format(point, '04x'))
        else:
            visible.append(char.encode(encoding, errors='backslashreplace').decode(encoding))
    result = ''.join(visible).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    for char in '|\\`[]*_\n\r':
        result = result.replace(char, '&#' + str(ord(char)) + ';')
    return result

def render(report, output):
    if output == 'json':
        return json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n'
    if output == 'markdown':
        lines = ['# Shapeledger comparison', '', '| Kind | Path | Details |', '| --- | --- | --- |']
        for change in report['changes']:
            details = {k: v for k, v in change.items() if k not in ('kind', 'path')}
            lines.append('| ' + ' | '.join((markdown_cell(v) for v in (change['kind'], change['path'], json.dumps(details, sort_keys=True)))) + ' |')
        lines.extend(['', 'Samples: before=' + str(report['before']['samples']) + ', after=' + str(report['after']['samples']), '', 'Observed differences are evidence from these samples, not proof of production errors.'])
        lines.append('Truncated: before=' + str(report['before'].get('truncated', 'unknown')).lower() + ', after=' + str(report['after'].get('truncated', 'unknown')).lower())
        return '\n'.join(lines) + '\n'
    lines = ['Shapeledger ' + VERSION, 'Samples: before=' + str(report['before']['samples']) + ', after=' + str(report['after']['samples'])]
    for side in ('before', 'after'):
        for path, node in sorted(report[side]['nodes'].items()):
            lines.append(side + ' ' + json.dumps(path, ensure_ascii=True) + ': ' + json.dumps(node, sort_keys=True, ensure_ascii=True))
    for change in report['changes']:
        lines.append(json.dumps(change, sort_keys=True, ensure_ascii=True))
    lines.append('Observed differences are sample evidence, not proof of production errors.')
    lines.append('Truncated: before=' + str(report['before'].get('truncated', 'unknown')).lower() + ', after=' + str(report['after'].get('truncated', 'unknown')).lower())
    return '\n'.join(lines) + '\n'

def positive_int(value):
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError('must be positive')
    return parsed

def probability(value):
    try:
        parsed = Decimal(value)
        valid = parsed.is_finite() and 0 <= parsed <= 1
    except (InvalidOperation, ValueError):
        valid = False
    if not valid:
        raise argparse.ArgumentTypeError('must be between 0 and 1')
    return parsed

def write_output(text):
    """Flush before declaring success, including argparse help/version output."""
    try:
        sys.stdout.write(text)
        sys.stdout.flush()
    except (OSError, ValueError, UnicodeError):
        try:
            descriptor = os.open(os.devnull, os.O_WRONLY)
            target = None
            try:
                target = sys.stdout.fileno()
                if descriptor != target:
                    os.dup2(descriptor, target)
            finally:
                if descriptor != target:
                    os.close(descriptor)
        except (OSError, ValueError, AttributeError):
            sys.stdout = open(os.devnull, 'w')
        raise ValueError('cannot write report') from None

class ReportParser(argparse.ArgumentParser):

    def _print_message(self, message, file=None):
        if message and file is sys.stdout:
            write_output(message)
        else:
            super()._print_message(message, file)

INSPECT_VIEWS = [
    "paths",
    "types",
    "missing",
    "nulls",
    "multitype",
    "empty-arrays",
    "deepest",
    "opportunities",
    "low-sample",
    "children",
    "elements",
    "null-only",
    "complete",
    "optional",
    "sparsity",
    "depths",
    "exact",
    "coverage",
    "handoff",
]


def inspect_baseline(payload, view="paths", path=None, min_observations=3):
    """Analyze validated aggregate counters, retaining unknown denominators."""
    if view not in INSPECT_VIEWS:
        raise ValueError("unknown inspection view")
    validate_baseline(payload, payload.get("label"))
    profile = payload["profile"]
    nodes = profile["nodes"]
    rows = [dict(path=p, depth=p.count("/"), **n) for p, n in sorted(nodes.items())]
    items = []
    if view == "paths":
        items = [
            dict(path=r["path"], depth=r["depth"], observations=r["observations"])
            for r in rows
        ]
    if view == "types":
        items = [
            dict(path=r["path"], counts=r["types"], denominator=r["observations"])
            for r in rows
        ]
    if view == "missing":
        items = sorted(
            [
                dict(
                    path=r["path"],
                    missing=r["missing"],
                    parent_objects=r["parent_objects"],
                )
                for r in rows
                if r.get("missing", 0) > 0
            ],
            key=lambda r: (-r["missing"], r["path"]),
        )
    if view == "nulls":
        items = sorted(
            [
                dict(path=r["path"], nulls=r["nulls"], denominator=r["observations"])
                for r in rows
                if r.get("nulls", 0) > 0
            ],
            key=lambda r: (-r["nulls"], r["path"]),
        )
    if view == "multitype":
        items = [
            dict(path=r["path"], types=sorted(r["types"]))
            for r in rows
            if len(r["types"]) > 1
        ]
    if view == "empty-arrays":
        items = [
            dict(
                path=r["path"],
                empty_arrays=r.get("empty_arrays", 0),
                array_observations=r["types"]["array"],
            )
            for r in rows
            if "array" in r["types"]
        ]
    if view == "deepest":
        deepest = max((r["depth"] for r in rows), default=None)
        items = [
            dict(path=r["path"], depth=r["depth"])
            for r in rows
            if r["depth"] == deepest
        ]
    if view == "opportunities":
        items = [
            dict(
                path=r["path"],
                parent_objects=r.get("parent_objects"),
                observations=r["observations"],
                presence=r.get("presence"),
            )
            for r in rows
        ]
    if view == "low-sample":
        items = [
            dict(
                path=r["path"],
                observations=r["observations"],
                threshold=min_observations,
            )
            for r in rows
            if r["observations"] < min_observations
        ]
    if view == "children":
        items = [
            dict(
                path=r["path"],
                object_observations=r["types"]["object"],
                children=sorted(
                    (p for p, n in nodes.items() if n.get("parent") == r["path"])
                ),
            )
            for r in rows
            if "object" in r["types"]
        ]
    if view == "elements":
        items = [
            dict(
                path=r["path"],
                array_observations=r["types"]["array"],
                element_types=sorted(nodes[r["path"] + "/i:*"]["types"])
                if r["path"] + "/i:*" in nodes
                else None,
            )
            for r in rows
            if "array" in r["types"]
        ]
    if view == "null-only":
        items = [
            dict(path=r["path"], observations=r["observations"])
            for r in rows
            if set(r["types"]) == {"null"}
        ]
    if view == "complete":
        items = [
            dict(
                path=r["path"],
                observations=r["observations"],
                parent_objects=r["parent_objects"],
            )
            for r in rows
            if r.get("parent_objects", 0) > 0 and r.get("missing") == 0
        ]
    if view == "optional":
        items = [
            dict(
                path=r["path"],
                observations=r["observations"],
                missing=r["missing"],
                parent_objects=r["parent_objects"],
            )
            for r in rows
            if r.get("missing", 0) > 0
        ]
    if view == "sparsity":
        counts = {"dense": 0, "partial": 0, "sparse": 0, "unknown": 0}
        for row in rows:
            parents = row.get("parent_objects")
            if parents is None:
                bucket = "unknown"
            elif 10 * row["missing"] < parents:
                bucket = "dense"
            elif 2 * row["missing"] < parents:
                bucket = "partial"
            else:
                bucket = "sparse"
            counts[bucket] += 1
        for name, low, high, inclusive in [
            ("dense", 0, 0.1, False),
            ("partial", 0.1, 0.5, False),
            ("sparse", 0.5, 1, True),
        ]:
            items.append(
                dict(
                    bucket=name,
                    paths=counts[name],
                    lower=low,
                    lower_inclusive=True,
                    upper=high,
                    upper_inclusive=inclusive,
                )
            )
        items.append(dict(bucket="unknown", paths=counts["unknown"]))
    if view == "depths":
        items = [
            dict(depth=d, paths=sum((r["depth"] == d for r in rows)))
            for d in sorted({r["depth"] for r in rows})
        ]
    if view == "exact":
        items = [r for r in rows if r["path"] == path]
    if view in ("coverage", "handoff"):
        fields = [r for r in rows if r.get("parent_objects", 0) > 0]
        complete = sum((r.get("missing") == 0 for r in fields))
        items = [
            dict(
                samples=profile["samples"],
                observed_paths=len(rows),
                field_paths=len(fields),
                complete_fields=complete,
                optional_fields=len(fields) - complete,
                complete_fraction=complete / len(fields) if fields else None,
                truncated=profile.get("truncated"),
                max_samples=profile.get("max_samples"),
            )
        ]
        if view == "handoff":
            items[0]["known_type_names"] = sorted({t for r in rows for t in r["types"]})
    return dict(
        tool="shapeledger",
        version=VERSION,
        view=view,
        scope="Validated aggregate baseline; observed samples only. Null means unknown or not applicable, never fabricated zero.",
        source={k: payload[k] for k in ("schema", "label", "shards")},
        sampling={k: profile.get(k) for k in ("samples", "truncated", "max_samples")},
        items=items,
    )


def inspection_demo_samples():
    return [
        {
            "id": 1,
            "optional": None,
            "only_null": None,
            "items": [],
            "meta": {"active": True},
        },
        {"id": 2, "items": [1, "synthetic"], "meta": {}},
        {"id": 3, "optional": "synthetic", "items": []},
    ]

def inspection_demo():
    profile = profile_values(inspection_demo_samples())
    return {
        "schema": SCHEMA,
        "label": "synthetic-demo",
        "shards": ["00000000000000000000000000000001"],
        "profile": dict(profile, truncated=False, max_samples=None),
    }


def coverage_passed(complete, fields, threshold):
    """Compare exact counters without expanding an unbounded decimal exponent."""
    if fields == 0:
        return False
    if complete == 0:
        return threshold == 0
    if threshold == 0 or threshold.adjusted() < -fields.bit_length():
        return True
    return Fraction(complete, fields) >= Fraction(threshold)


CONTRACT_KINDS = {'allowed-types': ['types'], 'required': [], 'min-observations': ['limit'], 'max-missing': ['limit'], 'max-nulls': ['limit'], 'min-parents': ['limit'], 'no-empty-arrays': [], 'element-types': ['types'], 'forbidden': []}
JSON_TYPES = {'null', 'boolean', 'number', 'string', 'object', 'array'}


def typed_path(value):
    if not isinstance(value, str) or (value != '$' and not value.startswith('$/')):
        return False
    for token in value.split('/')[1:]:
        if token == 'i:*':
            continue
        if not token.startswith('k:'):
            return False
        encoded = token[2:]
        index = 0
        while index < len(encoded):
            if encoded[index] == '~':
                if index + 1 == len(encoded) or encoded[index + 1] not in '01':
                    return False
                index += 2
            else:
                index += 1
    return True


def validate_contract(contract):
    if not isinstance(contract, dict) or set(contract) != {'schema', 'rules'} or contract['schema'] != 'shapeledger.contract/1' or not isinstance(contract['rules'], list) or not contract['rules']:
        raise ValueError('invalid contract')
    identities = set()
    for rule in contract['rules']:
        if not isinstance(rule, dict) or rule.get('kind') not in CONTRACT_KINDS or not isinstance(rule.get('id'), str) or not rule['id'].strip() or rule['id'] in identities or not typed_path(rule.get('path')):
            raise ValueError('invalid contract rule')
        identities.add(rule['id'])
        args = CONTRACT_KINDS[rule['kind']]
        if set(rule) != {'id', 'kind', 'path', *args}:
            raise ValueError('invalid contract arguments')
        if 'types' in args and (not isinstance(rule['types'], list) or not rule['types'] or any(not isinstance(t, str) or t not in JSON_TYPES for t in rule['types']) or len(set(rule['types'])) != len(rule['types'])):
            raise ValueError('invalid allowed types')
        if 'limit' in args and (type(rule['limit']) is not int or rule['limit'] < 0):
            raise ValueError('invalid contract limit')
    return contract


def rule_status(rule, evidence):
    present = evidence['observations'] is not None
    result = None
    if rule['kind'] == 'allowed-types' and present:
        result = set(evidence['types']) <= set(rule['types'])
    if rule['kind'] == 'required':
        result = True if present else False if evidence['samples'] > 0 and evidence['truncated'] is False else None
    if rule['kind'] == 'min-observations' and present:
        result = evidence['observations'] >= rule['limit']
    if rule['kind'] == 'max-missing' and evidence['missing'] is not None:
        result = evidence['missing'] <= rule['limit']
    if rule['kind'] == 'max-nulls' and present:
        result = evidence['nulls'] <= rule['limit']
    if rule['kind'] == 'min-parents' and evidence['parent_objects'] is not None:
        result = evidence['parent_objects'] >= rule['limit']
    if rule['kind'] == 'no-empty-arrays' and evidence['empty_arrays'] is not None:
        result = evidence['empty_arrays'] == 0
    if rule['kind'] == 'element-types' and evidence['element_types'] is not None:
        result = set(evidence['element_types']) <= set(rule['types'])
    if rule['kind'] == 'forbidden':
        result = False if present else True if evidence['samples'] > 0 and evidence['truncated'] is False else None
    return 'unknown' if result is None else 'pass' if result else 'fail'


def contract_check(payload, contract):
    validate_baseline(payload, payload.get('label'))
    validate_contract(contract)
    profile = payload['profile']
    checks = []
    for rule in contract['rules']:
        node = profile['nodes'].get(rule['path'])
        element = profile['nodes'].get(rule['path'] + '/i:*')
        evidence = dict(observations=node['observations'] if node else None, types=dict(node['types']) if node else None, parent_objects=node.get('parent_objects') if node else None, missing=node.get('missing') if node else None, nulls=node['nulls'] if node else None, empty_arrays=node.get('empty_arrays') if node else None, element_types=dict(element['types']) if element else None, samples=profile['samples'], truncated=profile.get('truncated'))
        checks.append(dict(rule=dict(rule), evidence=evidence, status=rule_status(rule, evidence)))
    status = 'fail' if any(r['status'] == 'fail' for r in checks) else 'unknown' if any(r['status'] == 'unknown' for r in checks) else 'pass'
    return dict(schema='shapeledger.check/1', version=VERSION, source={key: payload[key] for key in ('schema', 'label', 'shards')}, sampling={key: profile.get(key) for key in ('samples', 'truncated', 'max_samples')}, status=status, checks=checks)


def contract_demo():
    return dict(schema='shapeledger.contract/1', rules=[{'id': 'demo-allowed-types', 'kind': 'allowed-types', 'path': '$/k:optional', 'types': ['string']}, {'id': 'demo-required', 'kind': 'required', 'path': '$/k:optional'}, {'id': 'demo-min-observations', 'kind': 'min-observations', 'path': '$/k:optional', 'limit': 4}, {'id': 'demo-max-missing', 'kind': 'max-missing', 'path': '$/k:optional', 'limit': 0}, {'id': 'demo-max-nulls', 'kind': 'max-nulls', 'path': '$/k:optional', 'limit': 0}, {'id': 'demo-min-parents', 'kind': 'min-parents', 'path': '$/k:optional', 'limit': 4}, {'id': 'demo-no-empty-arrays', 'kind': 'no-empty-arrays', 'path': '$/k:items'}, {'id': 'demo-element-types', 'kind': 'element-types', 'path': '$/k:items', 'types': ['string']}, {'id': 'demo-forbidden', 'kind': 'forbidden', 'path': '$/k:optional'}])


def read_product(path):
    try:
        return decode(Path(path).read_text(encoding='utf-8'))
    except (OSError, UnicodeError, ValueError, RecursionError):
        raise ValueError('invalid product file') from None

def contract_template(payload):
    validate_baseline(payload, payload.get('label'))
    rules = [dict(id='observed-' + str(index), kind='allowed-types', path=path, types=sorted(node['types'])) for index, (path, node) in enumerate(sorted(payload['profile']['nodes'].items()), 1)]
    if not rules:
        raise ValueError('no observed paths for template')
    return dict(schema='shapeledger.contract/1', rules=rules)

CHECK_DIFF_FEATURES = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]


def validate_check(report):
    if not isinstance(report, dict) or set(report) != {'schema', 'version', 'source', 'sampling', 'status', 'checks'} or report['schema'] != 'shapeledger.check/1' or not isinstance(report['version'], str) or not isinstance(report['checks'], list) or not report['checks']:
        raise ValueError('invalid check report')
    source = report['source']
    if not isinstance(source, dict) or set(source) != {'schema', 'label', 'shards'} or source['schema'] not in {'shapeledger.profile/1', 'shapeledger.profile/2'} or not isinstance(source['label'], str) or not source['label'] or not isinstance(source['shards'], list) or not source['shards'] or any(not isinstance(s, str) or len(s) != 32 or any(c not in '0123456789abcdef' for c in s) for s in source['shards']) or len(set(source['shards'])) != len(source['shards']):
        raise ValueError('invalid check source')
    sampling = report['sampling']
    if not isinstance(sampling, dict) or set(sampling) != {'samples', 'truncated', 'max_samples'} or type(sampling['samples']) is not int or sampling['samples'] < 0 or sampling['truncated'] is not None and type(sampling['truncated']) is not bool or sampling['max_samples'] is not None and (type(sampling['max_samples']) is not int or sampling['max_samples'] <= 0):
        raise ValueError('invalid check sampling')
    samples, truncated, maximum = (sampling[key] for key in ('samples', 'truncated', 'max_samples'))
    if source['schema'] == 'shapeledger.profile/1':
        if truncated is not None or maximum is not None:
            raise ValueError('legacy sampling must remain unknown')
    elif type(truncated) is not bool:
        raise ValueError('sampling truncation must be recorded')
    if maximum is not None and (len(source['shards']) > 1 or samples > maximum or truncated is True and samples != maximum):
        raise ValueError('inconsistent sample cap')
    if truncated is True and (samples == 0 or maximum is None and len(source['shards']) < 2):
        raise ValueError('inconsistent sampling truncation')
    validate_contract(dict(schema='shapeledger.contract/1', rules=[item.get('rule') if isinstance(item, dict) else None for item in report['checks']]))
    paths = {}
    for check in report['checks']:
        if set(check) != {'rule', 'evidence', 'status'} or check['status'] not in ('pass', 'fail', 'unknown'):
            raise ValueError('invalid check result')
        evidence = check['evidence']
        names = {'observations', 'types', 'parent_objects', 'missing', 'nulls', 'empty_arrays', 'element_types', 'samples', 'truncated'}
        if not isinstance(evidence, dict) or set(evidence) != names or type(evidence['samples']) is not int or evidence['samples'] != samples or type(evidence['truncated']) is not type(truncated) or evidence['truncated'] != truncated:
            raise ValueError('invalid check evidence')
        for key in ('observations', 'parent_objects', 'missing', 'nulls', 'empty_arrays', 'samples'):
            if evidence[key] is not None and (type(evidence[key]) is not int or evidence[key] < 0):
                raise ValueError('invalid evidence counter')
        for key in ('types', 'element_types'):
            values = evidence[key]
            if values is not None and (not isinstance(values, dict) or not values or set(values) - JSON_TYPES or any(type(v) is not int or v <= 0 for v in values.values())):
                raise ValueError('invalid evidence types')
        observed = evidence['observations']
        path = check['rule']['path']
        if path in paths and paths[path] != evidence:
            raise ValueError('conflicting evidence for one path')
        paths[path] = evidence
        if observed is None:
            if any(evidence[key] is not None for key in ('types', 'parent_objects', 'missing', 'nulls', 'empty_arrays', 'element_types')):
                raise ValueError('unknown observation has counters')
            if path == '$' and samples > 0:
                raise ValueError('root evidence must exist for observed samples')
        else:
            if samples == 0:
                raise ValueError('observations without samples')
            types = evidence['types']
            if observed <= 0 or types is None or sum(types.values()) != observed or evidence['nulls'] != types.get('null', 0):
                raise ValueError('inconsistent evidence types')
            if evidence['parent_objects'] is not None:
                if evidence['missing'] is None or evidence['parent_objects'] != observed + evidence['missing']:
                    raise ValueError('inconsistent evidence denominator')
            elif evidence['missing'] is not None:
                raise ValueError('missing denominator')
            field = path != '$' and path.rsplit('/', 1)[1].startswith('k:')
            if field != (evidence['parent_objects'] is not None):
                raise ValueError('path category has invalid denominator')
            if path == '$' and observed != samples:
                raise ValueError('root observations must equal samples')
            if '/i:*' not in path and (observed > samples or field and evidence['parent_objects'] > samples):
                raise ValueError('object evidence exceeds sample opportunities')
            arrays = types.get('array', 0)
            if bool(arrays) != (evidence['empty_arrays'] is not None) or arrays and evidence['empty_arrays'] > arrays:
                raise ValueError('inconsistent empty arrays')
            elements = evidence['element_types']
            if arrays and bool(arrays - evidence['empty_arrays']) != bool(elements) or not arrays and elements is not None:
                raise ValueError('inconsistent array elements')
            if elements and sum(elements.values()) < arrays - evidence['empty_arrays']:
                raise ValueError('insufficient array element evidence')
        if check['status'] != rule_status(check['rule'], evidence):
            raise ValueError('inconsistent check status')
    for path, evidence in paths.items():
        if path == '$':
            continue
        parent_path, token = path.rsplit('/', 1)
        parent = paths.get(parent_path)
        if parent is None:
            continue
        if token == 'i:*' and parent['element_types'] != evidence['types']:
            raise ValueError('array child types disagree with parent')
        if evidence['observations'] is None:
            continue
        if parent['observations'] is None:
            raise ValueError('observed child has unknown parent')
        if token != 'i:*' and parent['types'].get('object', 0) != evidence['parent_objects']:
            raise ValueError('child opportunities disagree with parent')
    expected = 'fail' if any(c['status'] == 'fail' for c in report['checks']) else 'unknown' if any(c['status'] == 'unknown' for c in report['checks']) else 'pass'
    if report['status'] != expected:
        raise ValueError('inconsistent overall status')
    return report


def normalized_contract_rule(rule):
    result = dict(rule)
    if 'types' in result:
        result['types'] = sorted(result['types'])
    return result


def compare_checks(before, after):
    validate_check(before)
    validate_check(after)
    if before['source']['label'] != after['source']['label']:
        raise ValueError('check labels differ')
    left = {item['rule']['id']: item for item in before['checks']}
    right = {item['rule']['id']: item for item in after['checks']}
    items = []
    for identity in sorted(set(left) | set(right)):
        a, b = left.get(identity), right.get(identity)
        if a is None or b is None:
            items.append(dict(id=identity, path=(a or b)['rule']['path'], kind=(a or b)['rule']['kind'], transition='rule_added' if a is None else 'rule_removed', before=a['status'] if a else None, after=b['status'] if b else None))
            continue
        if normalized_contract_rule(a['rule']) != normalized_contract_rule(b['rule']):
            items.append(dict(id=identity, path=b['rule']['path'], kind=b['rule']['kind'], transition='rule_changed', before=a['status'], after=b['status']))
            continue
        transition = 'stable'
        if b['status'] == 'fail' and a['status'] != 'fail':
            transition = 'new_failure'
        elif a['status'] == 'fail' and b['status'] == 'pass':
            transition = 'recovered'
        if a['status'] != 'unknown' and b['status'] == 'unknown':
            transition = 'became_unknown'
        if a['status'] == 'unknown' and b['status'] != 'unknown':
            transition = 'became_decidable' if b['status'] == 'pass' else 'new_failure'
        item = dict(id=identity, path=b['rule']['path'], kind=b['rule']['kind'], transition=transition, before=a['status'], after=b['status'])
        item['evidence_deltas'] = {key: b['evidence'][key] - a['evidence'][key] if type(a['evidence'][key]) is int and type(b['evidence'][key]) is int else None for key in ('observations', 'parent_objects', 'missing', 'nulls', 'empty_arrays')}
        items.append(item)
    report = dict(schema='shapeledger.check-diff/1', version=VERSION, scope='Supplied aggregate evidence; rule changes are not measurement regressions.', items=items, new_failures=sum(item['transition'] == 'new_failure' for item in items))
    report['by_path'] = {name: dict(rules=sum(item['path'] == name for item in items), new_failures=sum(item['path'] == name and item['transition'] == 'new_failure' for item in items)) for name in sorted({item['path'] for item in items})}
    report['by_kind'] = {name: dict(rules=sum(item['kind'] == name for item in items), new_failures=sum(item['kind'] == name and item['transition'] == 'new_failure' for item in items)) for name in sorted({item['kind'] for item in items})}
    report['sources'] = {side: dict(source=value['source'], sampling=value['sampling']) for side, value in [('before', before), ('after', after)]}
    return report


def check_diff_demo():
    rules = [dict(id='new-failure', kind='allowed-types', path='$/k:optional', types=['string']), dict(id='recovered', kind='max-nulls', path='$/k:fixed', limit=0), dict(id='lost-evidence', kind='allowed-types', path='$/k:gone', types=['string']), dict(id='new-evidence', kind='allowed-types', path='$/k:arrived', types=['string'])]
    before, after = inspection_demo(), inspection_demo()
    before['profile'] = dict(profile_values([{'optional':'synthetic', 'fixed':None, 'gone':'synthetic'}]), truncated=False, max_samples=None)
    after['profile'] = dict(profile_values([{'optional':None, 'fixed':1, 'arrived':'synthetic'}, {'optional':'synthetic', 'fixed':2}]), truncated=False, max_samples=None)
    left = contract_check(before, dict(schema='shapeledger.contract/1', rules=rules + [dict(id='retired', kind='required', path='$/k:fixed')]))
    right = contract_check(after, dict(schema='shapeledger.contract/1', rules=rules + [dict(id='introduced', kind='required', path='$/k:fixed')]))
    return compare_checks(left, right)


def render_check_markdown(report):
    lines = ['# ShapeLedger contract-check changes', '', '| Rule | Path | Kind | Transition | Before | After |', '| --- | --- | --- | --- | --- | --- |']
    for item in report['items']:
        lines.append('| ' + ' | '.join(markdown_cell(item.get(key)) for key in ('id', 'path', 'kind', 'transition', 'before', 'after')) + ' |')
    lines.extend(['', 'New failures: ' + str(report['new_failures']), '', 'Aggregate sample evidence only. Changed rule definitions are not measurement regressions.'])
    return '\n'.join(lines) + '\n'



def parser():
    cli = ReportParser(description=__doc__)
    cli.add_argument('--version', action='version', version='shapeledger ' + VERSION)
    commands = cli.add_subparsers(dest='command', required=True)
    diff = commands.add_parser('compare', help='compare local JSON samples')
    diff.add_argument('before')
    diff.add_argument('after')
    diff.add_argument('--format', choices=['auto', 'json', 'jsonl'], default='auto')
    choices = ['text', 'json']
    choices.append('markdown')
    diff.add_argument('--output', choices=choices, default='text')
    diff.add_argument('--include', action='append', default=[], metavar='PATH')
    diff.add_argument('--exclude', action='append', default=[], metavar='PATH')
    diff.add_argument('--presence-threshold', type=probability, default=0.0, metavar='FRACTION')
    diff.add_argument('--fail-on', action='append', choices=['field_added', 'field_removed', 'type_added', 'type_removed', 'presence_changed'], default=[])
    snapshot = commands.add_parser('profile', help='export a value-free reusable baseline')
    snapshot.add_argument('input')
    snapshot.add_argument('--label', required=True)
    snapshot.add_argument('--save', required=True)
    snapshot.add_argument('--format', choices=['auto', 'json', 'jsonl'], default='auto')
    diff.add_argument('--baseline', action='store_true', help='read before as a named exported baseline file; stdin unsupported')
    diff.add_argument('--against-baseline', action='store_true', help='read both before and after as saved baselines of the same expected dataset label')
    diff.add_argument('--expect-label', help='required shared dataset label when using --baseline or --against-baseline')
    merge = commands.add_parser('merge', help='merge compatible disjoint baseline shards')
    merge.add_argument('inputs', nargs='+')
    merge.add_argument('--label', required=True)
    merge.add_argument('--save', required=True)
    diff.add_argument('--max-samples', type=positive_int)
    snapshot.add_argument('--max-samples', type=positive_int)
    inspection = commands.add_parser('inspect', help='inspect a validated value-free baseline or run a built-in synthetic demo')
    inspection.add_argument('input', nargs='?')
    inspection.add_argument('--demo', action='store_true')
    inspection.add_argument('--expect-label')
    inspection.add_argument('--view', choices=INSPECT_VIEWS, default='paths')
    inspection.add_argument('--path', help='exact typed path for the exact view')
    inspection.add_argument('--min-observations', type=positive_int, default=3)
    inspection.add_argument('--min-complete-fraction', type=probability)
    contract = commands.add_parser('check', help='check a validated baseline against a versioned contract')
    contract.add_argument('input', nargs='?')
    contract.add_argument('--contract')
    contract.add_argument('--expect-label')
    contract.add_argument('--demo', action='store_true')
    contract.add_argument('--save', help='new destination for a reusable check product; never overwrites')
    contract_template_cli = commands.add_parser('contract-template', help='generate editable allowed-type rules from a validated baseline')
    contract_template_cli.add_argument('input', nargs='?')
    contract_template_cli.add_argument('--expect-label')
    contract_template_cli.add_argument('--demo', action='store_true')
    regression = commands.add_parser('check-diff', help='compare two saved contract-check products')
    regression.add_argument('before', nargs='?')
    regression.add_argument('after', nargs='?')
    regression.add_argument('--demo', action='store_true')
    regression.add_argument('--fail-on-new', action='store_true')
    regression.add_argument('--output', choices=['json', 'markdown'], default='json')
    workbench = commands.add_parser('workbench', help='offline interactive value-free field directory; save HTML and open locally')
    workbench.add_argument('input', nargs='?')
    workbench.add_argument('--label')
    workbench.add_argument('--save', required=True, metavar='NEW_HTML')
    workbench.add_argument('--demo', action='store_true')
    workbench.add_argument('--format', choices=['auto', 'json', 'jsonl'], default='auto')
    workbench.add_argument('--max-samples', type=positive_int)
    workbench.add_argument('--baseline', action='store_true', help='input is a saved baseline; validate with --label')
    return cli


WORKBENCH_TEMPLATE = '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; img-src \'none\'; connect-src \'none\'; form-action \'none\'; base-uri \'none\'"><title>ShapeLedger 离线工作台</title><style>body{margin:0;background:#f5f5ef;color:#172b2b;font:16px/1.5 system-ui}main{max-width:1280px;margin:auto;padding:30px}header{border-bottom:3px solid #22756a;margin-bottom:20px}h1{font-size:32px;margin:0}h2{font-size:20px}small,.muted{color:#526766}button,input,select,textarea{font:inherit;padding:8px;border:1px solid #809a94;border-radius:4px}button{background:white;color:#164c45;cursor:pointer}button:hover,button[aria-pressed=true]{background:#d8ebe3}button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid #b26926}button:disabled{opacity:.45;cursor:default}label{display:inline-flex;gap:8px;align-items:center;margin:4px 12px 4px 0}.tools{padding:12px;background:#e7eee8;margin:12px 0;display:flex;gap:8px;flex-wrap:wrap;align-items:center}.layout{display:grid;grid-template-columns:minmax(320px,1fr) minmax(280px,.8fr);gap:18px}.panel{background:white;border:1px solid #c8d6ce;border-radius:6px;padding:16px}#rows{display:grid;gap:7px}.row{text-align:left;width:100%;display:flex;justify-content:space-between;gap:15px;overflow-wrap:anywhere}.row.active{border:2px solid #196251;background:#e3f0e7}.badge{white-space:nowrap}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f5f0;padding:10px}textarea{box-sizing:border-box;width:100%;min-height:95px}#summary{font-weight:600}#printView{border:2px solid #22756a;padding:20px;margin-top:20px}table{border-collapse:collapse;width:100%}th,td{padding:8px;text-align:left;border-bottom:1px solid #ddd;overflow-wrap:anywhere}a{color:#165c55}#feedback{min-height:24px}@media(max-width:760px){main{padding:16px}.layout{grid-template-columns:1fr}}@media print{main > :not(#printView), #printView button{display:none!important}#printView{border:0;margin:0}body{background:white}}</style><main><header><p>本地运行 · 离线 · v3.49.0</p><h1>ShapeLedger 离线工作台</h1><p>浏览已观察到的证据，整理需要交接的条目。</p></header><p id="origin"></p><p class="muted">人工审阅：not_recorded。生成、选择和导出均不能证明已执行或已人工审阅。</p><details><summary>使用自己的本地文件</summary><pre id="command"></pre><p>直接打开生成的 HTML，无需网络或服务器。名称和路径仍然可见；若标识敏感，请保存在本地。</p></details><div class="tools" id="controls"></div><div id="breadcrumbs" class="tools"></div><div id="groups"></div><p id="summary" role="status" aria-live="polite"></p><p id="unknown"></p><div id="keyboard"></div><div class="layout"><section class="panel"><h2>已观察条目</h2><div id="rows"></div></section><section class="panel" id="detail"></section></div><p id="feedback" role="status" aria-live="polite"></p><section id="draft" class="panel"></section><section id="comparison" class="panel"></section><section id="provenance"></section><article id="printView" hidden></article><details id="shapeWorkbench"><summary>根记录形状目录</summary><div id="shapeGroups"></div><div id="shapeTools"></div><div id="shapeResult" aria-live="polite"></div></details>\n</main><script id="dataset" type="application/json">DATASET</script><script>\nconst data=JSON.parse(document.getElementById(\'dataset\').textContent);\nconst $=id=>document.getElementById(id);\nconst rows=data.rows;\nconst inputKinds = {\'user-diff\':\'用户提供的补丁\',\'user-samples\':\'用户提供的样本\',\'synthetic-demo\':\'内置合成示例\',\'saved-baseline\':\'已保存的基线\'};\nconst sourceTitle = data.input_kind === \'synthetic-demo\' ? \'内置合成示例\' : data.source;\nconst kindTitle = inputKinds[data.input_kind] || \'未知输入类别\';\n$(\'origin\').textContent = \'来源：\' + sourceTitle + \' · 输入类别：\' + kindTitle;\n$(\'command\').textContent=data.command;\nconst state={query:\'\',category:\'\',sort:\'source\',directory:\'\',threshold:0,metadata:false,selected:new Set(),candidates:false,active:null,hunk:0,extension:\'\',notes:{},type:\'\',multitype:false,missing:false,depth:\'\',ancestor:\'$\',leaves:false,min:0};\nconst filters=[];\nconst categoryLabels={add:\'新增\',delete:\'移除\',modify:\'修改\',binary:\'二进制\',mode:\'模式元数据\',rename:\'重命名\',copy:\'复制\',unknown:\'未知\'};\nconst typeLabels={null:\'null（显式空值）\',object:\'object（对象）\',array:\'array（数组）\',string:\'string（字符串）\',number:\'number（数字）\',boolean:\'boolean（布尔）\'};\nconst afterRender=[];\nconst details=[];\nconst controls=$(\'controls\');\nfunction elem(tag,text,parent){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(parent)parent.appendChild(e);return e;}\nfunction button(label,callback,parent=controls){const b=elem(\'button\',label,parent);b.type=\'button\';b.onclick=callback;return b;}\nfunction choice(label,options,callback){const l=elem(\'label\',label,controls),s=elem(\'select\',undefined,l);for(const [value,title] of options){const o=elem(\'option\',title,s);o.value=value;}s.onchange=()=>{callback(s.value);render();};return s;}\nfunction toggle(label,key){const l=elem(\'label\',undefined,controls),c=elem(\'input\',undefined,l);c.type=\'checkbox\';elem(\'span\',label,l);c.onchange=()=>{state[key]=c.checked;render();};return c;}\nfunction number(label, callback) {\n    const field = elem(\'label\', label, controls);\n    const input = elem(\'input\', undefined, field);\n    input.type = \'number\';\n    input.min = \'0\';\n    input.step = \'1\';\n    input.value = \'0\';\n    const validationMessage = \'请输入非负整数\';\n    input.oninput = () => {\n        const feedback = $(\'feedback\');\n        input.setCustomValidity(\'\');\n        const value = Number(input.value);\n        if (!input.validity.valid || !Number.isSafeInteger(value) || value < 0) {\n            input.setCustomValidity(validationMessage);\n            feedback.textContent = validationMessage;\n            return;\n        }\n        if (feedback.textContent === validationMessage) feedback.textContent = \'\';\n        callback(value);\n        render();\n    };\n    return input;\n}\nfunction show(value){return value===null||value===undefined?\'未知／不适用\':String(value);}\nfunction active(){return rows.find(r=>r.id===state.active);}\nfunction matches(){let found=rows.filter(r=>filters.every(fn=>fn(r)));const key=state.sort;if(key!==\'source\')found.sort((a,b)=>{const x=a[key],y=b[key];if(x===null||x===undefined)return y===null||y===undefined?a.order-b.order:1;if(y===null||y===undefined)return -1;return y-x||a.order-b.order;});return found;}\nfunction selectRow(row){state.active=row.id;state.hunk=0;render();}\nfunction renderDetail(){const box=$(\'detail\');box.replaceChildren();const row=active();if(!row){elem(\'p\',\'选择一项，查看已观察到的证据。\',box);return;}elem(\'h2\',row.path,box);elem(\'p\',\'出现项／字段标识：\'+row.id,box);for(const fn of details)fn(row,box);}\nfunction render(){const found=matches();$(\'summary\').textContent=found.length+\' 项匹配 / 共 \'+rows.length+\' 项 · \'+state.selected.size+\' 项已选\';$(\'rows\').replaceChildren();if(!found.length)elem(\'p\',rows.length?\'没有匹配项。请清除筛选或扩大范围。\':\'输入中没有已观察字段。请提供非空的 JSON/JSONL 样本。\',$(\'rows\'));for(const row of found){const b=button(row.path,()=>selectRow(row),$(\'rows\'));b.className=\'row\'+(row.id===state.active?\' active\':\'\');b.dataset.rowId=String(row.id);b.setAttribute(\'aria-pressed\',String(row.id===state.active));elem(\'span\',row.caption,b);}renderDetail();for(const fn of afterRender)fn(found);}\nfunction download(name,text,type=\'text/plain\'){const u=URL.createObjectURL(new Blob([text],{type}));const a=elem(\'a\');a.href=u;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000);$(\'feedback\').textContent=\'已下载：\'+name;}\nfunction picked(){return rows.filter(r=>state.selected.has(r.id));}\nfunction escaped(value){return \'<code>\'+Array.from(String(value)).map(c=>\'&#\'+c.codePointAt(0)+\';\').join(\'\')+\'</code>\';}\nfunction selectionControls(row,box){const b=button(state.selected.has(row.id)?\'从交接清单移除\':\'加入交接清单\',()=>{if(state.selected.has(row.id))state.selected.delete(row.id);else state.selected.add(row.id);render();},box);b.setAttribute(\'aria-pressed\',String(state.selected.has(row.id)));}\nfunction table(parent,columns,items){const t=elem(\'table\',undefined,parent),head=elem(\'tr\',undefined,elem(\'thead\',undefined,t));for(const column of columns)elem(\'th\',column,head);const body=elem(\'tbody\',undefined,t);for(const item of items){const tr=elem(\'tr\',undefined,body);for(const v of item)elem(\'td\',show(v),tr);}return t;}\nfunction printSummary(title, items) {\n    const box = $(\'printView\');\n    box.hidden = false;\n    box.replaceChildren();\n    elem(\'h2\', title, box);\n    elem(\'p\', \'来源：\' + sourceTitle + \' · 输入类别：\' + kindTitle + \' · 版本：\' + data.version, box);\n    elem(\'h3\', \'筛选范围\', box);\n    const range = [[\'搜索字段路径\', state.query || \'全部\'], [\'已观察类型\', typeLabels[state.type] || \'全部\'],\n        [\'仅看多类型字段\', state.multitype ? \'是\' : \'否\'], [\'仅看可判定的缺失字段\', state.missing ? \'是\' : \'否\'],\n        [\'路径精确深度\', state.depth || \'全部\'], [\'结构子树\', state.ancestor], [\'仅看叶字段\', state.leaves ? \'是\' : \'否\'],\n        [\'最少观察次数\', state.min], [\'排序\', sorting.selectedOptions[0].textContent]];\n    table(box, [\'筛选项\', \'当前设置\'], range);\n    elem(\'p\', \'当前匹配 \' + matches().length + \' 项，本摘要列出 \' + items.length + \' 项。\', box);\n    elem(\'p\', \'人工审阅：not_recorded。生成、选择和导出均不能证明已执行或已人工审阅。\', box);\n    table(box, [\'路径\',\'已观察类型及次数\',\'观察次数\',\'显式 null 数\',\'缺失次数\',\'父对象次数\'], items.map(r => [r.path,Object.entries(r.types).map(([t,k])=>(typeLabels[t]||t)+\' × \'+k).join(\'、\'),r.observations,r.nulls,r.missing,r.parent_objects]));\n    button(\'打印已生成摘要\', () => window.print(), box);\n}\n// feature-10\ndetails.push((r,b)=>elem(\'p\',\'观察次数：\'+show(r.observations),b));\n// feature-11\nconst search=elem(\'label\',\'搜索字段路径\',controls),q=elem(\'input\',undefined,search);q.type=\'search\';q.oninput=()=>{state.query=q.value;render();};button(\'清除搜索\',()=>{q.value=\'\';state.query=\'\';render();});filters.push(r=>r.path.toLowerCase().includes(state.query.toLowerCase()));\n// feature-12\ndetails.push((r,b)=>{elem(\'h3\',\'已观察类型证据\',b);table(b,[\'类型\',\'观察次数\'],Object.entries(r.types));});\n// feature-13\nchoice(\'已观察类型\',[[\'\',\'全部类型\'],...Array.from(new Set(rows.flatMap(r=>Object.keys(r.types)))).sort().map(v=>[v,typeLabels[v]||v])],v=>state.type=v);filters.push(r=>!state.type||Object.hasOwn(r.types,state.type));\n// feature-14\ntoggle(\'仅看多类型字段\',\'multitype\');filters.push(r=>!state.multitype||Object.keys(r.types).length>1);\n// feature-15\nconst sorting=choice(\'字段排序\',[[\'source\',\'路径顺序\'],[\'nulls\',\'显式 null 数从多到少\']],v=>state.sort=v);details.push((r,b)=>elem(\'p\',\'显式 null：\'+r.nulls+\' / \'+r.observations+\' 次已观察值（与缺失分开）\',b));\n// feature-16\ntoggle(\'仅看可判定的缺失字段\',\'missing\');const decidableMissing = r => !state.missing || (r.parent_objects !== null && r.missing > 0);\nfilters.push(decidableMissing);details.push((r,b)=>elem(\'p\',\'缺失次数：\'+show(r.missing)+\'／父对象次数：\'+show(r.parent_objects),b));afterRender.push(()=>{$(\'unknown\').textContent=\'缺失分母未知／不适用：\'+rows.filter(r => r.parent_objects === null && filters.every(filter => filter !== decidableMissing ? filter(r) : true)).length+\' 项（按其余筛选条件统计）\';});\n// feature-17\nchoice(\'路径精确深度\',[[\'\',\'全部深度\'],...Array.from(new Set(rows.map(r=>r.depth))).sort((a,b)=>a-b).map(v=>[String(v),String(v)])],v=>state.depth=v);filters.push(r=>state.depth===\'\'||r.depth===Number(state.depth));\n// feature-18\nconst subtree=choice(\'结构子树\',[[\'$\',\'根节点 $\'],...rows.filter(r=>r.path!==\'$\'&&(r.depth===1||\'object\' in r.types||\'array\' in r.types)).map(r=>[r.path,r.path])],v=>state.ancestor=v);filters.push(r=>r.path===state.ancestor||r.path.startsWith(state.ancestor+\'/\'));\n// feature-19\nafterRender.push(()=>{const box=$(\'breadcrumbs\');box.replaceChildren();const tokens=state.ancestor.split(\'/\');for(let i=0;i<tokens.length;i++){const path=tokens.slice(0,i+1).join(\'/\');button(i?tokens[i]:\'根节点 $\',()=>{state.ancestor=path;subtree.value=path;render();},box);}});\n// feature-20\ntoggle(\'仅看叶字段\',\'leaves\');filters.push(r=>!state.leaves||!rows.some(child=>child.path.startsWith(r.path+\'/\')));\n// feature-21\nconst observedSort=elem(\'option\',\'观察次数从多到少\',sorting);observedSort.value=\'observations\';\n// feature-22\nnumber(\'最少观察次数（包含边界）\',v=>state.min=v);filters.push(r=>r.observations!==null&&r.observations>=state.min);\n// feature-23\ndetails.push(selectionControls);\n// feature-24\nbutton(\'下载已选字段 JSON\',()=>download(\'shapeledger-fields.json\',JSON.stringify({schema:\'shapeledger.handoff/1\',source:data.source,label:data.label,scope:\'仅含所给样本的聚合证据，不含样本值。\',fields:picked().map(r=>({path:r.path,types:r.types,observations:r.observations,nulls:r.nulls,missing:r.missing,parent_objects:r.parent_objects}))},null,2)+\'\\n\',\'application/json\'));\n// feature-25\nbutton(\'生成允许类型契约草案\',()=>{const rules=picked().filter(r=>Object.keys(r.types).length).map((r,i)=>({id:\'selected-\'+(i+1),kind:\'allowed-types\',path:r.path,types:Object.keys(r.types).sort()}));const box=$(\'draft\');box.replaceChildren();elem(\'h2\',\'可编辑的样本契约草案\',box);elem(\'p\',\'采纳为正式策略前，请核对并编辑。任何规则均不能证明生产覆盖。\',box);if(!rules.length){elem(\'p\',\'请至少选择一个具有已观察类型的字段。\',box);return;}const editor=elem(\'textarea\',undefined,box);editor.value=JSON.stringify({schema:\'shapeledger.contract/1\',rules},null,2);editor.setAttribute(\'aria-label\',\'契约草案 JSON\');button(\'下载契约草案\',()=>{try{const parsed=JSON.parse(editor.value);if(parsed.schema!==\'shapeledger.contract/1\'||!Array.isArray(parsed.rules))throw Error();download(\'shapeledger-contract.json\',JSON.stringify(parsed,null,2)+\'\\n\',\'application/json\');}catch{$(\'feedback\').textContent=\'JSON 契约草案格式错误。请继续编辑，未下载任何文件。\';}},box);});\n// feature-26\nbutton(\'对照两个已选字段\',()=>{const box=$(\'comparison\');box.replaceChildren();const items=picked();if(items.length!==2){elem(\'p\',\'请恰好选择两个字段进行对照。\',box);return;}elem(\'h2\',\'字段证据对照\',box);elem(\'p\',\'来源：\'+sourceTitle+\' · 数据标签：\'+data.label,box);table(box,[\'路径\',\'类型\',\'观察次数\',\'显式 null\',\'缺失次数\'],items.map(r=>[r.path,JSON.stringify(r.types),r.observations,r.nulls,r.missing]));});\n// feature-27\nconst topGroups=elem(\'section\',undefined,$(\'groups\'));elem(\'h2\',\'顶层字段分组\',topGroups);for(const name of Array.from(new Set(rows.filter(r=>r.depth>0).map(r=>r.path.split(\'/\').slice(0,2).join(\'/\')))).sort()){const items=rows.filter(r=>r.path===name||r.path.startsWith(name+\'/\'));button(name+\' · \'+items.length+\' 条路径\',()=>{state.ancestor=name;subtree.value=name;render();},topGroups);}\n// feature-28\nconst provenance = elem(\'details\', undefined, $(\'provenance\'));\nelem(\'summary\', \'输入来源与采样证据\', provenance);\ntable(provenance, [\'项目\',\'观察结果\'], [\n    [\'来源\', sourceTitle], [\'输入类别\', kindTitle], [\'数据标签\', data.label],\n    [\'格式标识\', data.schema], [\'分片标识\', data.shards.join(\'、\')], [\'样本数\', data.samples],\n    [\'已截断\', data.truncated === null ? \'未知／不适用\' : data.truncated ? \'是\' : \'否\'], [\'最多样本数\', data.max_samples]\n]);\nelem(\'p\', \'已观察样本不能证明生产环境中不存在某字段，也不能证明完整覆盖。\', provenance);\n// feature-29\nbutton(\'生成字段交接摘要\',()=>{const selected=picked(),scope=selected.length?selected:matches();printSummary(selected.length?\'已选字段交接\':\'当前字段范围\',scope.map(r=>({path:r.path,types:r.types,observations:r.observations,nulls:r.nulls,missing:r.missing,parent_objects:r.parent_objects})));elem(\'p\',\'样本数：\'+data.samples+\' · 已截断：\'+(data.truncated===null?\'未知／不适用\':data.truncated?\'是\':\'否\')+\' · 最多样本数：\'+show(data.max_samples)+\' · 数据标签：\'+data.label,$(\'printView\'));});\n{\nconst shapeGroups = $(\'shapeGroups\'), tools = $(\'shapeTools\'), result = $(\'shapeResult\');\nconst catalog = data.shapes ?? [];\nconst catalogKnown = data.shapes !== null;\nconst displayKind = kind => ({object:\'对象\',array:\'数组\',number:\'数字\',string:\'字符串\',boolean:\'布尔值\',null:\'null\'})[kind];\nfunction kindNames(types) { return types.map(displayKind).join(\'、\'); }\nfunction clearResult() { result.replaceChildren(); }\nfunction say(text) { elem(\'p\',text,result); }\nfunction samplingText() { return data.truncated ? `仅观察已读取的 ${data.samples} 条记录；输入有截断。` : `记录数：${data.samples}。`; }\nfunction action(name, run, parent=tools) {\n    return button(name, () => { clearResult(); if (catalogKnown) run(); else say(\'已保存的字段基线没有根记录同现证据。\'); }, parent);\n}\nfunction textField(name, parent=tools) { return elem(\'input\',undefined,elem(\'label\',name,parent)); }\nfunction choose(name, options, parent=tools) {\n    const select = elem(\'select\',undefined,elem(\'label\',name,parent));\n    for (const [value,text] of options) elem(\'option\',text,select).value = value;\n    return select;\n}\nfunction shapeIndex(shape) {\n    const index = new Map();\n    function visit(node,path) {\n        if (!index.has(path)) index.set(path,new Map());\n        index.get(path).set(JSON.stringify(node),node);\n        if (node[0] === \'object\') for (const [key,child] of node[1]) visit(child,path + \'/\' + key);\n        if (node[0] === \'array\') for (const child of node[1]) visit(child,path + \'/i:*\');\n    }\n    visit(shape,\'$\');\n    return index;\n}\nconst shapesById = new Map(catalog.map(entry => [entry.id,entry]));\nconst byShape = new Map(catalog.map(entry => [entry.id,shapeIndex(entry.shape)]));\nfunction structureAt(entry,path) { return Array.from(byShape.get(entry.id).get(path)?.values() ?? []); }\nfunction typesAt(entry,path) { return [...new Set(structureAt(entry,path).map(node => node[0]))].sort(); }\nfunction shapeSummary(entry) { return [entry.id,displayKind(entry.shape[0]),entry.count]; }\nfunction invalidPath(path) { return !/^\\$(?:\\/(?:k:(?:[^~/]|~[01])*|i:\\*))*$/u.test(path); }\nfunction verifiedPath(input) {\n    const path = input.value;\n    if (invalidPath(path)) { say(\'请输入以 $ 开头的类型路径，例如 $/k:items 或 $/k:items/i:*。\'); return null; }\n    return path;\n}\nif (!catalogKnown) elem(\'p\',\'已保存的字段基线没有根记录同现证据。\',shapeGroups);\nelse {\n    elem(\'p\',`观察到 ${catalog.length} 种根记录形状。${samplingText()}`,shapeGroups);\n    if (catalog.length) table(shapeGroups,[\'形状标识\',\'根类型\',\'记录数\'],catalog.map(shapeSummary));\n    else elem(\'p\',\'当前输入没有可分组的样本记录。\',shapeGroups);\n}\nconst choices = catalog.map(entry => [entry.id,`${entry.id} · ${entry.count} 条记录`]);\nconst shapeOne = choose(\'形状一\',choices);\nfunction pickedShape(control) { return shapesById.get(control.value); }\nfunction ordinalText(group) { return group.samples.join(\'、\'); }\naction(\'查看形状样本序号\', () => {\n    const entry = pickedShape(shapeOne);\n    if (!entry) return say(\'没有可检查的根记录形状。\');\n    say(`${entry.id} · 样本序号（从 1 开始，独立于物理行）：${ordinalText(entry)}。`);\n});\naction(\'查看仅出现一次的形状\', () => {\n    say(samplingText());\n    const single = catalog.filter(entry => entry.count === 1);\n    if (!single.length) return say(\'观察范围内没有仅出现一次的形状。\');\n    table(result,[\'形状标识\',\'根类型\',\'样本序号\'],single.map(entry => [entry.id,displayKind(entry.shape[0]),ordinalText(entry)]));\n});\nconst shapeTwo = choose(\'形状二\',choices);\nif (choices.length > 1) shapeTwo.selectedIndex = 1;\nfunction twoShapes() {\n    const a = pickedShape(shapeOne), b = pickedShape(shapeTwo);\n    if (!a || !b || a.id === b.id) { say(\'请选择两种不同的形状。\'); return null; }\n    return [a,b];\n}\naction(\'比较独有结构路径\', () => {\n    const pair = twoShapes();\n    if (!pair) return;\n    const [a,b] = pair.map(entry => byShape.get(entry.id));\n    const unique = [...Array.from(a.keys()).filter(path => !b.has(path)).sort().map(path => [\'形状一\',path]),\n                    ...Array.from(b.keys()).filter(path => !a.has(path)).sort().map(path => [\'形状二\',path])];\n    if (unique.length) table(result,[\'独有侧\',\'类型路径\'],unique);\n    else say(\'这两种形状没有独有的结构路径。\');\n});\naction(\'比较共有路径的观测类型\', () => {\n    const pair = twoShapes();\n    if (!pair) return;\n    const [first,second] = pair;\n    const common = Array.from(byShape.get(first.id).keys()).filter(path => byShape.get(second.id).has(path)).sort();\n    table(result,[\'共有路径\',\'形状一观测类型\',\'形状二观测类型\'],common.map(path => [\n        path,kindNames(typesAt(first,path)),kindNames(typesAt(second,path))]));\n});\naction(\'查看所有形状共有路径\', () => {\n    if (!catalog.length) return say(\'没有已观察形状可计算共有路径。\');\n    const common = Array.from(byShape.get(catalog[0].id).keys()).filter(path => catalog.every(entry => byShape.get(entry.id).has(path))).sort();\n    say(samplingText());\n    table(result,[\'类型路径\',\'覆盖形状数\',\'覆盖记录数\'],common.map(path => [path,catalog.length,data.samples]));\n});\nconst reverseGroup = elem(\'div\',undefined,tools);\nconst reversePath = textField(\'反查字段路径\',reverseGroup);\naction(\'反查包含路径的形状\', () => {\n    const path = verifiedPath(reversePath);\n    if (!path) return;\n    const found = catalog.filter(entry => byShape.get(entry.id).has(path));\n    say(`${path} · ${found.length} 种形状 · ${found.reduce((total,entry) => total + entry.count,0)} 条记录。`);\n    if (found.length) table(result,[\'形状标识\',\'记录数\',\'观测类型\'],found.map(entry => [entry.id,entry.count,kindNames(typesAt(entry,path))]));\n}, reverseGroup);\nfunction explainMissing(entry,path) {\n    const edge = path.lastIndexOf(\'/\');\n    const parent = path.slice(0,edge), token = path.slice(edge+1);\n    const parentTypes = typesAt(entry,parent);\n    if (!parentTypes.length) return \'父路径未观察到\';\n    const expected = token === \'i:*\' ? \'array\' : \'object\';\n    if (!parentTypes.includes(expected)) return \'父结构不适用（\' + kindNames(parentTypes) + \'）\';\n    return token === \'i:*\' ? \'父数组为空\' : \'父对象未观察到该键\';\n}\naction(\'反查未观察到路径的形状\', () => {\n    const path = verifiedPath(reversePath);\n    if (!path) return;\n    const found = catalog.filter(entry => !byShape.get(entry.id).has(path));\n    if (!found.length) return say(\'观察范围内没有缺少该路径的形状。\');\n    table(result,[\'形状标识\',\'记录数\',\'未观察到的原因\'],found.map(entry => [entry.id,entry.count,explainMissing(entry,path)]));\n}, reverseGroup);\nconst coGroup = elem(\'div\',undefined,tools);\nconst leftPath = textField(\'左侧同现路径\',coGroup), rightPath = textField(\'右侧同现路径\',coGroup);\nfunction coEvidence() {\n    const left = verifiedPath(leftPath);\n    if (!left) return null;\n    const right = verifiedPath(rightPath);\n    if (!right) return null;\n    const entries = [[],[],[],[]];\n    for (const entry of catalog) {\n        const paths = byShape.get(entry.id);\n        const index = paths.has(left) ? paths.has(right) ? 0 : 1 : paths.has(right) ? 2 : 3;\n        entries[index].push(entry);\n    }\n    return entries;\n}\naction(\'统计两路径同现\', () => {\n    const entries = coEvidence();\n    if (!entries) return;\n    say(samplingText());\n    const names = [\'同现\',\'仅左\',\'仅右\',\'均未观察\'];\n    table(result,[\'同现类别\',\'根记录数\'],entries.map((items,index) => [names[index],items.reduce((sum,entry) => sum + entry.count,0)]));\n}, coGroup);\naction(\'定位同现样本序号\', () => {\n    const entries = coEvidence();\n    if (!entries) return;\n    const ordinals = entries[0].flatMap(entry => entry.samples).sort((a,b) => a-b);\n    say(`同现的原始样本序号（从 1 开始）：${ordinals.join(\'、\') || \'无\'}。`);\n}, coGroup);\nconst arrayGroup = elem(\'div\',undefined,tools);\nconst arrayPath = textField(\'数组类型路径\',arrayGroup);\nfunction arrayCategories(entry,path) {\n    const states = new Set();\n    for (const node of structureAt(entry,path)) {\n        if (node[0] !== \'array\') states.add(\'已观察非数组（\' + displayKind(node[0]) + \'）\');\n        else states.add(node[1].length === 0 ? \'空数组\' : node[1].length === 1 ? \'单一元素形状\' : \'混合元素形状\');\n    }\n    return Array.from(states).sort().join(\'、\') || \'路径未观察\';\n}\naction(\'比较数组元素形状\', () => {\n    const path = verifiedPath(arrayPath);\n    if (!path) return;\n    table(result,[\'根形状标识\',\'记录数\',\'观察类别\'],catalog.map(entry => [entry.id,entry.count,arrayCategories(entry,path)]));\n}, arrayGroup);\nconst arrayObject = choose(\'数组元素对象形状\',[],arrayGroup);\nlet objectsPath = null;\narrayPath.addEventListener(\'input\', () => { objectsPath = null; arrayObject.replaceChildren(); });\naction(\'载入元素对象形状\', () => {\n    const path = verifiedPath(arrayPath);\n    if (!path) return;\n    arrayObject.replaceChildren();\n    objectsPath = path;\n    const seen = new Set();\n    for (const entry of catalog) for (const node of structureAt(entry,path + \'/i:*\')) {\n        if (node[0] !== \'object\') continue;\n        const key = JSON.stringify(node);\n        if (!seen.has(key)) { seen.add(key); elem(\'option\',key,arrayObject).value = key; }\n    }\n    say(seen.size ? `可以选择 ${seen.size} 种元素对象形状。` : \'该数组路径未观察到对象元素。\');\n}, arrayGroup);\naction(\'反查数组元素对象形状\', () => {\n    if (!objectsPath || !arrayObject.value) return say(\'请先载入并选择数组元素对象形状。\');\n    const found = catalog.filter(entry => byShape.get(entry.id).get(objectsPath + \'/i:*\')?.has(arrayObject.value));\n    table(result,[\'根形状标识\',\'记录数\',\'样本序号\'],found.map(entry => [entry.id,entry.count,ordinalText(entry)]));\n}, arrayGroup);\nconst regroupingPath = textField(\'分群子树路径\');\nfunction canonicalKey(value) {\n    return JSON.stringify(value).replace(/[\\u007f-\\uffff]/g, unit => \'\\\\u\' + unit.charCodeAt(0).toString(16).padStart(4,\'0\'));\n}\nasync function structuralDigest(value) {\n    const bytes = new TextEncoder().encode(canonicalKey(value));\n    const hash = await crypto.subtle.digest(\'SHA-256\',bytes);\n    return Array.from(new Uint8Array(hash),byte => byte.toString(16).padStart(2,\'0\')).join(\'\');\n}\nlet operationSequence = 0;\ntools.addEventListener(\'click\', () => { operationSequence++; }, true);\ntools.addEventListener(\'input\', () => { operationSequence++; }, true);\nfunction currentOperation() {\n    const revision = operationSequence;\n    return () => revision === operationSequence;\n}\naction(\'按结构子树重新分群\', async () => {\n    const path = verifiedPath(regroupingPath);\n    if (!path) return;\n    const current = currentOperation();\n    try {\n        const groups = new Map();\n        for (const entry of catalog) {\n            const nodes = structureAt(entry,path).sort((a,b) => canonicalKey(a)<canonicalKey(b)?-1:canonicalKey(a)>canonicalKey(b)?1:0);\n            const key = canonicalKey(nodes);\n            const existing = groups.get(key) ?? {nodes,count:0,samples:[]};\n            existing.count += entry.count;\n            for (const ordinal of entry.samples) existing.samples.push(ordinal);\n            groups.set(key,existing);\n        }\n        const items = await Promise.all(Array.from(groups.values(), async group => [\n            group.nodes.length ? await structuralDigest(group.nodes) : \'子树缺失\',\n            group.nodes.length ? kindNames([...new Set(group.nodes.map(node => node[0]))]) : \'未观察到\',\n            group.count,group.samples.sort((a,b) => a-b).join(\'、\')]));\n        if (!current()) return;\n        items.sort((a,b) => b[2]-a[2] || (a[0]<b[0]?-1:1));\n        table(result,[\'子树形状标识\',\'子树类型\',\'记录数\',\'样本序号\'],items);\n    } catch { if (current()) say(\'无法完成子树分群或计算结构指纹。\'); }\n});\nfunction proportion(count,total) {\n    return total === 0 ? \'未知（0 条记录）\' : `${count} / ${total}（${(100*count/total).toFixed(2)}%）`;\n}\naction(\'查看形状记录占比\', () => {\n    const entry = pickedShape(shapeOne);\n    if (!entry) return say(\'没有可计算占比的已观察形状。\');\n    say(samplingText());\n    table(result,[\'形状标识\',\'已读取记录占比\'],[[entry.id,proportion(entry.count,data.samples)]]);\n});\nconst directorySchema = \'shapeledger.shape-directory/1\';\nfunction exportJSON(filename,value) { download(filename,JSON.stringify(value,null,2) + \'\\n\',\'application/json\'); }\nfunction directory() {\n    return {schema:directorySchema,samples:data.samples,truncated:data.truncated,max_samples:data.max_samples,\n        groups:catalog.map(({id,shape,count}) => ({id,shape,count}))};\n}\naction(\'下载形状目录 JSON\', () => exportJSON(\'shapeledger-shapes.json\',directory()));\nconst directoryTools = elem(\'div\',undefined,tools);\nfunction jsonArea(name,parent=directoryTools) { return elem(\'textarea\',undefined,elem(\'label\',name,parent)); }\nfunction openLocalJson(label,editor,parent=directoryTools) {\n    const picker = textField(label,parent);\n    picker.type = \'file\';\n    picker.accept = \'application/json,.json\';\n    let selected = 0;\n    picker.onchange = async () => {\n        const revision = ++selected, file = picker.files[0];\n        if (!file) return;\n        try { const contents = await file.text(); if (revision === selected) editor.value = contents; }\n        catch { if (revision === selected) { clearResult(); say(\'无法读取所选本地 JSON 文件。\'); } }\n        finally { if (revision === selected) picker.value = \'\'; }\n    };\n}\nconst oldDirectory = jsonArea(\'旧形状目录 JSON\'), newDirectory = jsonArea(\'候选形状目录 JSON\');\nopenLocalJson(\'打开旧形状目录文件\',oldDirectory);\nopenLocalJson(\'打开候选形状目录文件\',newDirectory);\nfunction codepointOrder(a,b) {\n    const left = [...a], right = [...b];\n    for (let i=0; i<Math.min(left.length,right.length); i++) {\n        const order = left[i].codePointAt(0)-right[i].codePointAt(0);\n        if (order) return order;\n    }\n    return left.length-right.length;\n}\nfunction validStructure(node) {\n    if (!Array.isArray(node)) return false;\n    if (node.length === 1) return [\'number\',\'string\',\'boolean\',\'null\'].includes(node[0]);\n    if (node.length !== 2 || !Array.isArray(node[1])) return false;\n    const children = node[1];\n    if (node[0] === \'object\') return children.every((pair,index) => Array.isArray(pair) && pair.length===2 &&\n        typeof pair[0]===\'string\' && pair[0].startsWith(\'k:\') && !invalidPath(\'$/\' + pair[0]) && !pair[0].includes(\'/\') &&\n        (!index || codepointOrder(children[index-1][0],pair[0])<0) && validStructure(pair[1]));\n    if (node[0] === \'array\') return children.every((child,index) => validStructure(child) &&\n        (!index || canonicalKey(children[index-1]) < canonicalKey(child)));\n    return false;\n}\nfunction integer(value,minimum) { return Number.isSafeInteger(value) && value>=minimum; }\nasync function checkedShapes(groups, withCount) {\n    if (!Array.isArray(groups)) throw Error(\'形状条目应为数组。\');\n    const seen = new Set();\n    for (const entry of groups) {\n        if (!entry || typeof entry.id !== \'string\' || !/^[a-f0-9]{64}$/.test(entry.id) || seen.has(entry.id) ||\n            !validStructure(entry.shape) || (withCount && !integer(entry.count,1))) throw Error(\'形状标识、结构或计数无效。\');\n        seen.add(entry.id);\n    }\n    for (const entry of groups) if (entry.id !== await structuralDigest(entry.shape)) throw Error(\'形状指纹与结构不一致。\');\n    return new Map(groups.map(item => [item.id,item]));\n}\nfunction parsedEditor(editor) {\n    try { return JSON.parse(editor.value); }\n    catch { throw Error(\'请输入有效的 JSON 文件内容。\'); }\n}\nasync function readDirectory(editor) {\n    const parsed = parsedEditor(editor);\n    if (!parsed || parsed.schema!==directorySchema || !integer(parsed.samples,0) ||\n        ![null,false,true].includes(parsed.truncated) || !(parsed.max_samples===null || integer(parsed.max_samples,1)))\n        throw Error(\'形状目录的格式或采样信息不正确。\');\n    if (parsed.max_samples!==null && (parsed.samples>parsed.max_samples || (parsed.truncated===true && parsed.samples!==parsed.max_samples)))\n        throw Error(\'形状目录的采样上限与记录数不一致。\');\n    const map = await checkedShapes(parsed.groups,true);\n    const counted = [...map.values()].reduce((sum,entry) => sum + BigInt(entry.count),0n);\n    if (BigInt(parsed.samples) !== counted) throw Error(\'形状计数之和与样本数不一致。\');\n    return {samples:parsed.samples,truncated:parsed.truncated,map};\n}\nfunction evidenceText(name,input) {\n    return `${name}读入 ${input.samples} 条记录，截断：${input.truncated===true?\'是\':input.truncated===false?\'否\':\'未知\'}。`;\n}\nasync function compareDirectories(compare) {\n    const current = currentOperation();\n    const pending = await Promise.allSettled([readDirectory(oldDirectory),readDirectory(newDirectory)]);\n    if (!current()) return;\n    for (const [index,item] of pending.entries()) if (item.status===\'rejected\') say(`${index?\'候选\':\'旧\'}目录：${item.reason.message}`);\n    if (pending.some(item => item.status===\'rejected\')) return;\n    const [old,next] = pending.map(item => item.value);\n    say(evidenceText(\'旧目录\',old)); say(evidenceText(\'候选目录\',next));\n    compare(old,next);\n}\nfunction directoryComparison(name,compare) {\n    button(name, () => { clearResult(); compareDirectories(compare); }, directoryTools);\n}\ndirectoryComparison(\'比较候选新增形状\', (old,next) => {\n    const added = [...next.map.values()].filter(entry => !old.map.has(entry.id));\n    if (added.length) table(result,[\'候选独有形状标识\',\'候选记录数\'],added.map(entry => [entry.id,entry.count]));\n    else say(\'候选目录没有观察到独有形状。\');\n});\ndirectoryComparison(\'比较候选未观察的旧形状\', (old,next) => {\n    const missing = [...old.map.values()].filter(entry => !next.map.has(entry.id));\n    if (missing.length) table(result,[\'候选未观察的旧形状标识\',\'旧记录数\'],missing.map(entry => [entry.id,entry.count]));\n    else say(\'候选目录观察到了所有旧目录形状。\');\n});\ndirectoryComparison(\'比较共同形状占比\', (old,next) => {\n    if (!old.samples || !next.samples) say(\'至少一侧未读取记录，占比分母未知。\');\n    const shared = [...next.map.values()].filter(entry => old.map.has(entry.id));\n    if (!shared.length) return say(\'两份目录没有共同观测到的形状。\');\n    table(result,[\'共有形状标识\',\'旧侧占比\',\'候选占比\',\'变化（百分点）\'],shared.map(entry => {\n        const previous = old.map.get(entry.id);\n        const change = (entry.count/next.samples-previous.count/old.samples)*100;\n        return [entry.id,proportion(previous.count,old.samples),proportion(entry.count,next.samples),change.toFixed(2)];\n    }));\n});\nconst rulesTools = elem(\'div\',undefined,tools);\nconst allowedSchema = \'shapeledger.shape-allowlist/1\', allowed = new Map();\naction(\'将形状一加入允许清单\', () => {\n    const entry = pickedShape(shapeOne);\n    if (!entry) return say(\'请先选择一个观察到的根记录形状。\');\n    allowed.set(entry.id,{id:entry.id,shape:entry.shape});\n    say(`允许清单现有 ${allowed.size} 种形状。`);\n},rulesTools);\naction(\'清空允许清单草案\', () => { allowed.clear(); say(\'已清空当前页面中的清单草案。\'); },rulesTools);\naction(\'下载允许形状清单 JSON\', () => {\n    if (!allowed.size) return say(\'请至少加入一种允许形状。\');\n    exportJSON(\'shapeledger-shape-allowlist.json\',{schema:allowedSchema,groups:[...allowed.values()].sort((a,b) => a.id<b.id?-1:1)});\n},rulesTools);\nconst allowedEditor = jsonArea(\'允许形状清单 JSON\',rulesTools);\nopenLocalJson(\'打开允许形状清单文件\',allowedEditor,rulesTools);\nasync function violations(report) {\n    const current = currentOperation();\n    try {\n        const parsed = parsedEditor(allowedEditor);\n        if (!parsed || parsed.schema !== allowedSchema) throw Error(\'允许形状清单格式不正确。\');\n        const rules = await checkedShapes(parsed.groups,false);\n        if (!rules.size) throw Error(\'允许形状清单内至少需要一种有效形状。\');\n        if (current()) report(catalog.filter(entry => !rules.has(entry.id)));\n    } catch (error) { if (current()) say(error.message); }\n}\naction(\'检查允许清单外形状\', () => violations(items => {\n    say(samplingText());\n    const total = items.reduce((sum,entry) => sum+entry.count,0);\n    say(`允许清单外共 ${items.length} 种形状、${total} 条已读取记录。`);\n    if (items.length) table(result,[\'清单外形状标识\',\'记录数\',\'样本序号\'],items.map(entry => [entry.id,entry.count,ordinalText(entry)]));\n}),rulesTools);\nconst outOfListLimit = textField(\'允许的清单外记录数\',rulesTools);\noutOfListLimit.inputMode = \'numeric\';\nfunction evaluateLimit(then) {\n    const raw = outOfListLimit.value, limit = Number(raw);\n    if (!/^(0|[1-9][0-9]*)$/.test(raw) || !integer(limit,0)) return say(\'请输入有效的非负整数记录上限。\');\n    return violations(items => {\n        const outside = items.reduce((sum,entry) => sum + entry.count,0);\n        const status = outside > limit ? \'over_limit\' : data.truncated===false ? \'passed\' : \'limited\';\n        const samples = items.flatMap(entry => entry.samples).sort((a,b) => a-b);\n        then({schema:\'shapeledger.shape-allowlist-check/1\',status,limit,outside_records:outside,\n            samples_read:data.samples,truncated:data.truncated,samples});\n    });\n}\nfunction showEvaluation(check) {\n    const names = {over_limit:\'超限\',passed:\'通过\',limited:\'受限\'};\n    say(samplingText());\n    say(`结论：${names[check.status]} · 清单外 ${check.outside_records} 条 · 上限 ${check.limit} 条。`);\n    say(`清单外样本序号：${check.samples.join(\'、\') || \'无\'}。`);\n}\naction(\'评估允许清单外记录上限\', () => evaluateLimit(showEvaluation),rulesTools);\naction(\'下载清单验收 JSON\', () => evaluateLimit(check => {\n    showEvaluation(check);\n    exportJSON(\'shapeledger-shape-check.json\',check);\n}),rulesTools);\n// new workbench actions\n}\nrender();\n</script></html>'

def save_workbench(path, html):
    """Publish complete UTF-8 HTML exclusively on the destination filesystem."""
    path = Path(path)
    payload = html.encode('utf-8')
    folder = tempfile.TemporaryDirectory(prefix='.workbench-save-', dir=path.parent,
                                         ignore_cleanup_errors=True)
    try:
        temporary = Path(folder.name) / 'workbench.html'
        temporary.write_bytes(payload)
        if os.name == 'nt':
            os.rename(temporary, path)
        else:
            os.link(temporary, path)
    finally:
        try:
            folder.cleanup()
        except OSError:
            pass


def workbench_html(model):
    # Neutralize every HTML-sensitive character inside the data script.
    serialized = json.dumps(model, ensure_ascii=True, allow_nan=False)
    serialized = serialized.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return WORKBENCH_TEMPLATE.replace('DATASET', serialized)


def shape_key(structure):
    return json.dumps(structure, ensure_ascii=True, separators=(',', ':'))


def record_shape(value):
    """Represent structure using only typed key tokens and JSON kinds."""
    observed = kind(value)
    if observed == 'object':
        return [observed, sorted((key_path('$', key)[2:], record_shape(child))
                                 for key, child in value.items())]
    if observed == 'array':
        unique = {}
        for child in value:
            child_shape = record_shape(child)
            unique[shape_key(child_shape)] = child_shape
        return [observed, [unique[key] for key in sorted(unique)]]
    return [observed]


def catalogue_sample(groups, ordinal, value):
    structure = record_shape(value)
    canonical = shape_key(structure)
    group = groups.get(canonical)
    if group is None:
        group = {'id': hashlib.sha256(canonical.encode('ascii')).hexdigest(),
                 'shape': structure, 'count': 0, 'samples': []}
        groups[canonical] = group
    group['count'] += 1
    group['samples'].append(ordinal)


def workbench_model(payload, input_kind, source='local samples', shapes=None):
    validate_baseline(payload, payload.get('label'))
    profile = payload['profile']
    rows = []
    for index, (path, node) in enumerate(sorted(profile['nodes'].items())):
        row = dict(path=path, id=path, order=index, depth=path.count('/'),
                   observations=node['observations'], types=node['types'], nulls=node['nulls'],
                   missing=node.get('missing'), parent_objects=node.get('parent_objects'),
                   caption=str(node['observations']) + ' 次观察')
        rows.append(row)
    return dict(rows=rows, source=source, input_kind=input_kind, version=VERSION,
                schema=payload['schema'], label=payload['label'], shards=payload['shards'],
                shapes=shapes, samples=profile['samples'], truncated=profile.get('truncated'),
                max_samples=profile.get('max_samples'),
                command='python shapeledger.py workbench samples.json --label api --save fields.html')


def workbench_run(args):
    groups = {}
    shapes = None
    if args.demo:
        if args.input or args.label or args.baseline or args.format != 'auto' or args.max_samples is not None:
            raise ValueError('demo cannot combine with input options')
        payload, input_kind, source = inspection_demo(), 'synthetic-demo', 'synthetic-demo'
        for ordinal, value in enumerate(inspection_demo_samples(), 1):
            catalogue_sample(groups, ordinal, value)
    else:
        if not args.input or not args.label:
            raise ValueError('input and nonempty dataset label required')
        if args.baseline:
            if args.max_samples is not None or args.format != 'auto':
                raise ValueError('baseline cannot combine with sample parsing options')
            payload = load_baseline(args.input, args.label)
        else:
            profile = load_samples(args.input, args.format, args.max_samples,
                                   on_sample=lambda ordinal, value: catalogue_sample(groups, ordinal, value))
            payload = export_profile(profile, args.label)
        input_kind, source = ('saved-baseline' if args.baseline else 'user-samples'), args.input
    if input_kind != 'saved-baseline':
        shapes = sorted(groups.values(), key=lambda item: (-item['count'], item['id']))
    save_workbench(args.save, workbench_html(workbench_model(payload, input_kind, source, shapes)))
    write_output('已保存离线工作台；请在本地打开新 HTML。人工审阅：not_recorded。\n')
    return 0


def main(argv=None):
    try:
        cli = parser()
        args = cli.parse_args(argv)
        if args.command == 'workbench':
            return workbench_run(args)
        if args.command == 'check':
            if args.demo:
                if args.input or args.contract or args.expect_label:
                    raise ValueError('demo cannot combine with input options')
                payload, contract = inspection_demo(), contract_demo()
            else:
                if not args.input or not args.contract or not args.expect_label:
                    raise ValueError('check requires baseline, contract, and expected label')
                payload, contract = load_baseline(args.input, args.expect_label), read_product(args.contract)
            report = contract_check(payload, contract)
            if args.save:
                write_baseline(args.save, report)
            write_output(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n')
            return 0 if report['status'] == 'pass' else 1
        if args.command == 'contract-template':
            if args.demo:
                if args.input or args.expect_label:
                    raise ValueError('demo cannot combine with input options')
                payload = inspection_demo()
            else:
                if not args.input or not args.expect_label:
                    raise ValueError('baseline and expected label required')
                payload = load_baseline(args.input, args.expect_label)
            write_output(json.dumps(contract_template(payload), sort_keys=True, indent=2) + '\n')
            return 0
        if args.command == 'check-diff':
            if args.demo:
                if args.before or args.after:
                    raise ValueError('demo cannot combine with files')
                report = check_diff_demo()
            else:
                if not args.before or not args.after:
                    raise ValueError('two check products required')
                report = compare_checks(read_product(args.before), read_product(args.after))
            write_output(render_check_markdown(report) if args.output == 'markdown' else json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n')
            return 1 if args.fail_on_new and report['new_failures'] else 0
        if args.command == 'inspect':
            if args.demo:
                if args.input or args.expect_label:
                    raise ValueError('demo cannot combine with baseline input')
                payload = inspection_demo()
            else:
                if not args.input or not args.expect_label:
                    raise ValueError('inspect requires input and expected label, or --demo')
                payload = load_baseline(args.input, args.expect_label)
            if args.view == 'exact' and not args.path:
                raise ValueError('exact view requires --path')
            report = inspect_baseline(payload, args.view, getattr(args, 'path', None), getattr(args, 'min_observations', 3))
            gate = getattr(args, 'min_complete_fraction', None)
            if gate is not None:
                if args.view != 'coverage':
                    raise ValueError('coverage gate requires coverage view')
                report['gate'] = dict(min_complete_fraction=str(gate), passed=coverage_passed(report['items'][0]['complete_fields'], report['items'][0]['field_paths'], gate))
            write_output(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + '\n')
            return 1 if gate is not None and not report['gate']['passed'] else 0
        if args.command == 'merge':
            payload = merge_baselines([load_baseline(path, args.label) for path in args.inputs], args.label)
            write_baseline(args.save, payload)
            return 0
        if args.command == 'profile':
            if not args.label:
                raise ValueError('label must not be empty')
            profile = load_samples(args.input, args.format, getattr(args, 'max_samples', None))
            write_baseline(args.save, export_profile(profile, args.label))
            return 0
        if args.before == '-' and args.after == '-':
            raise ValueError('stdin may be used for only one side')
        sources = {'before': {'kind': 'samples'}, 'after': {'kind': 'samples'}}
        if args.against_baseline and (args.max_samples is not None or args.format != 'auto'):
            raise ValueError('--against-baseline cannot use sample parsing or limit options')
        if args.baseline or args.against_baseline:
            if args.before == '-' or (args.against_baseline and args.after == '-'):
                raise ValueError('baseline stdin is not supported; use a baseline file')
            if not args.expect_label:
                raise ValueError('--baseline or --against-baseline requires --expect-label')
            payload = load_baseline(args.before, args.expect_label)
            before = payload['profile']
            sources['before'] = {'kind': 'baseline', **{key: payload[key] for key in ('schema', 'label', 'shards')}}
        else:
            before = load_samples(args.before, getattr(args, 'format', 'auto'), getattr(args, 'max_samples', None))
        if args.against_baseline:
            payload = load_baseline(args.after, args.expect_label)
            after = payload['profile']
            sources['after'] = {'kind': 'baseline', **{key: payload[key] for key in ('schema', 'label', 'shards')}}
        else:
            after = load_samples(args.after, getattr(args, 'format', 'auto'), getattr(args, 'max_samples', None))
        changes = compare(before, after, getattr(args, 'include', ()), getattr(args, 'exclude', ()), getattr(args, 'presence_threshold', 0.0))
        report = {'tool': 'shapeledger', 'version': VERSION, 'before': before, 'after': after, 'changes': changes}
        if args.against_baseline:
            report['sources'] = sources
        write_output(render(report, getattr(args, 'output', 'text')))
        if any((change['kind'] in args.fail_on for change in changes)):
            return 1
        return 0
    except (ValueError, OSError, RecursionError, OverflowError, TypeError, KeyError, AttributeError):
        sys.stderr.write('shapeledger: input/report error')
        error = sys.exception()
        if isinstance(error, ValueError) and str(error) in ('invalid JSON document', 'cannot read UTF-8 input', 'stdin may be used for only one side', '--baseline or --against-baseline requires --expect-label', '--against-baseline cannot use sample parsing or limit options', 'invalid or incompatible baseline, label, or counters', 'duplicate or overlapping baseline shards', 'label must not be empty', 'refusing to overwrite existing output', 'baseline stdin is not supported; use a baseline file', 'cannot write report'):
            sys.stderr.write(': ' + str(error))
        elif isinstance(error, ValueError) and str(error).startswith('invalid JSONL at line ') and str(error)[22:].isdigit():
            sys.stderr.write(': ' + str(error))
        sys.stderr.write('\n')
        return 2
if __name__ == '__main__':
    sys.exit(main())
