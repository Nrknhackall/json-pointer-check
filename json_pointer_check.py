"""Validate RFC 6901 JSON Pointer syntax and resolve local targets."""
from __future__ import annotations
import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

@dataclass
class PointerResult:
    index: int
    syntax_valid: bool
    resolved: bool
    target_type: str = ""
    code: str = ""

@dataclass
class Report:
    document_valid: bool
    pointers: list[PointerResult]
    issue: str = ""

def _no_duplicate_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result

def parse_pointer(pointer: str) -> list[str]:
    if pointer == '':
        return []
    if not pointer.startswith('/'):
        raise ValueError('pointer must be empty or begin with slash')
    result = []
    for token in pointer[1:].split('/'):
        i = 0
        while i < len(token):
            if token[i] == '~' and (i + 1 >= len(token) or token[i + 1] not in '01'):
                raise ValueError('invalid escape')
            i += 2 if token[i] == '~' else 1
        result.append(token.replace('~1', '/').replace('~0', '~'))
    return result

def resolve(document, tokens: list[str]):
    current = document
    for token in tokens:
        if isinstance(current, dict):
            if token not in current:
                raise KeyError
            current = current[token]
        elif isinstance(current, list):
            if token == '-' or not token.isascii() or not token.isdigit() or (len(token) > 1 and token.startswith('0')):
                raise KeyError
            index = int(token)
            if index >= len(current):
                raise KeyError
            current = current[index]
        else:
            raise KeyError
    return current

def audit_text(text: str, pointers: list[str]) -> Report:
    try:
        document = json.loads(text, object_pairs_hook=_no_duplicate_pairs,
                              parse_constant=lambda _v: (_ for _ in ()).throw(ValueError('non-standard constant')))
    except (json.JSONDecodeError, ValueError, RecursionError):
        return Report(False, [], 'invalid_json')
    results = []
    for index, pointer in enumerate(pointers, 1):
        try:
            tokens = parse_pointer(pointer)
        except ValueError:
            results.append(PointerResult(index, False, False, code='invalid_pointer'))
            continue
        try:
            target = resolve(document, tokens)
        except (KeyError, TypeError, ValueError):
            results.append(PointerResult(index, True, False, code='target_not_found'))
            continue
        if target is None:
            target_type = 'null'
        elif isinstance(target, bool):
            target_type = 'boolean'
        elif isinstance(target, dict):
            target_type = 'object'
        elif isinstance(target, list):
            target_type = 'array'
        elif isinstance(target, str):
            target_type = 'string'
        elif isinstance(target, (int, float)):
            target_type = 'number'
        else:
            target_type = 'unknown'
        results.append(PointerResult(index, True, True, target_type))
    return Report(True, results)

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Validate and resolve JSON Pointer paths without printing document values.')
    parser.add_argument('file', type=Path)
    parser.add_argument('pointer', nargs='+', help='RFC 6901 pointer; use "" for the root')
    args = parser.parse_args(argv)
    try:
        text = args.file.read_text(encoding='utf-8-sig', errors='strict')
    except UnicodeError:
        print(json.dumps(asdict(Report(False, [], 'invalid_utf8'))))
        return 2
    except OSError as exc:
        print(f'error: cannot read input ({exc.__class__.__name__})', file=sys.stderr)
        return 2
    report = audit_text(text, args.pointer)
    print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    if not report.document_valid:
        return 2
    return 1 if any(not item.syntax_valid or not item.resolved for item in report.pointers) else 0

if __name__ == '__main__':
    raise SystemExit(main())
