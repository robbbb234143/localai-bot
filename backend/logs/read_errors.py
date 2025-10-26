#!/usr/bin/env python3
"""Small helper to lookup entries in backend/logs/errors.jsonl by error_id.

Usage:
  python backend/logs/read_errors.py deadbeef

This prints matching JSON lines prettified for inspection.
"""
import sys
import json
from pathlib import Path


def find_error(error_id: str):
    path = Path(__file__).resolve().parent / 'errors.jsonl'
    if not path.exists():
        print(f'No logs file found at {path}', file=sys.stderr)
        return 2
    found = False
    with path.open('r', encoding='utf-8') as f:
        for line in f:
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get('error_id') == error_id:
                print(json.dumps(obj, indent=2, ensure_ascii=False))
                found = True
    if not found:
        print(f'No entries found for {error_id}', file=sys.stderr)
        return 1
    return 0


def main():
    if len(sys.argv) < 2:
        print('Usage: read_errors.py <error_id>', file=sys.stderr)
        return 2
    return find_error(sys.argv[1])


if __name__ == '__main__':
    raise SystemExit(main())
