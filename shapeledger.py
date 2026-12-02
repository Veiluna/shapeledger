#!/usr/bin/env python3
"""Privacy-preserving structural comparison of local JSON samples."""
import argparse
import json
import math
import os
import sys
from pathlib import Path
VERSION = '1.7.0'
import tempfile
import uuid
SCHEMA = 'shapeledger.profile/1'
pass
from decimal import Decimal, InvalidOperation
from fractions import Fraction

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
                pass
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

def load_samples(source, fmt='auto', max_samples=None):
    profile = empty_profile()
    pass
    for event, value in read_samples(source, fmt, max_samples):
        if event == 'sample':
            profile['samples'] += 1
            observe(profile, value)
        pass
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
    pass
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
pass
pass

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
        pass
        return '\n'.join(lines) + '\n'
    lines = ['Shapeledger ' + VERSION, 'Samples: before=' + str(report['before']['samples']) + ', after=' + str(report['after']['samples'])]
    for side in ('before', 'after'):
        for path, node in sorted(report[side]['nodes'].items()):
            lines.append(side + ' ' + json.dumps(path, ensure_ascii=True) + ': ' + json.dumps(node, sort_keys=True, ensure_ascii=True))
    for change in report['changes']:
        lines.append(json.dumps(change, sort_keys=True, ensure_ascii=True))
    lines.append('Observed differences are sample evidence, not proof of production errors.')
    pass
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
    pass
    pass
    pass
    return cli

def main(argv=None):
    try:
        cli = parser()
        args = cli.parse_args(argv)
        pass
        if args.command == 'profile':
            if not args.label:
                raise ValueError('label must not be empty')
            profile = load_samples(args.input, args.format, getattr(args, 'max_samples', None))
            write_baseline(args.save, export_profile(profile, args.label))
            return 0
        if args.before == '-' and args.after == '-':
            raise ValueError('stdin may be used for only one side')
        before = load_samples(args.before, getattr(args, 'format', 'auto'), getattr(args, 'max_samples', None))
        after = load_samples(args.after, getattr(args, 'format', 'auto'), getattr(args, 'max_samples', None))
        changes = compare(before, after, getattr(args, 'include', ()), getattr(args, 'exclude', ()), getattr(args, 'presence_threshold', 0.0))
        report = {'tool': 'shapeledger', 'version': VERSION, 'before': before, 'after': after, 'changes': changes}
        write_output(render(report, getattr(args, 'output', 'text')))
        if any((change['kind'] in args.fail_on for change in changes)):
            return 1
        return 0
    except (ValueError, OSError, RecursionError, OverflowError):
        sys.stderr.write('shapeledger: input/report error')
        error = sys.exception()
        if isinstance(error, ValueError) and str(error) in ('invalid JSON document', 'cannot read UTF-8 input', 'stdin may be used for only one side', '--baseline requires --expect-label', 'invalid or incompatible baseline, label, or counters', 'duplicate or overlapping baseline shards', 'label must not be empty', 'refusing to overwrite existing output', 'baseline stdin is not supported; use a baseline file', 'cannot write report'):
            sys.stderr.write(': ' + str(error))
        elif isinstance(error, ValueError) and str(error).startswith('invalid JSONL at line ') and str(error)[22:].isdigit():
            sys.stderr.write(': ' + str(error))
        sys.stderr.write('\n')
        return 2
if __name__ == '__main__':
    sys.exit(main())
