#!/usr/bin/env python3
'''Tiny SQLite cache for text-to-vector responses.'''

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SCHEMA = '''
CREATE TABLE IF NOT EXISTS vectors (
    key TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    vector TEXT NOT NULL,
    dims INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    hits INTEGER NOT NULL DEFAULT 0
);
'''

def text_key(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def connect(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    if path.parent and str(path.parent) not in ('', '.'):
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute(SCHEMA)
    conn.execute('PRAGMA user_version = 1')
    return conn

def _validate_vector(vector: Any) -> list[float]:
    if not isinstance(vector, list) or not vector:
        raise ValueError('vector must be a non-empty JSON array')
    clean: list[float] = []
    for item in vector:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise ValueError('vector entries must be numbers')
        value = float(item)
        if not math.isfinite(value):
            raise ValueError('vector entries must be finite')
        clean.append(value)
    return clean

def put_vector(conn: sqlite3.Connection, text: str, vector: Iterable[float]) -> dict[str, Any]:
    if not text:
        raise ValueError('text must not be empty')
    values = _validate_vector(list(vector))
    key = text_key(text)
    payload = json.dumps(values, separators=(',', ':'))
    now = datetime.now(timezone.utc).isoformat(timespec='seconds')
    conn.execute(
        '''
        INSERT INTO vectors (key, text, vector, dims, created_at, hits)
        VALUES (?, ?, ?, ?, ?, 0)
        ON CONFLICT(key) DO UPDATE SET
            text = excluded.text,
            vector = excluded.vector,
            dims = excluded.dims,
            created_at = excluded.created_at
        ''',
        (key, text, payload, len(values), now),
    )
    conn.commit()
    return {'key': key, 'dims': len(values), 'created_at': now}

def get_vector(conn: sqlite3.Connection, text: str) -> dict[str, Any] | None:
    key = text_key(text)
    row = conn.execute(
        'SELECT key, text, vector, dims, created_at, hits FROM vectors WHERE key = ?',
        (key,),
    ).fetchone()
    if row is None:
        return None
    conn.execute('UPDATE vectors SET hits = hits + 1 WHERE key = ?', (key,))
    conn.commit()
    return {
        'key': row['key'],
        'text': row['text'],
        'vector': json.loads(row['vector']),
        'dims': row['dims'],
        'created_at': row['created_at'],
        'hits': row['hits'] + 1,
    }

def cache_stats(conn: sqlite3.Connection) -> dict[str, Any]:
    row = conn.execute(
        'SELECT COUNT(*) AS entries, COALESCE(SUM(hits), 0) AS hits, '
        'COALESCE(MAX(dims), 0) AS max_dims FROM vectors'
    ).fetchone()
    return {'entries': row['entries'], 'hits': row['hits'], 'max_dims': row['max_dims']}

def parse_vector(raw: str) -> list[float]:
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError('vector must be valid JSON') from exc
    return _validate_vector(parsed)

def _read_text_arg(value: str) -> str:
    if value == '-':
        return sys.stdin.read()
    return value

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='veccache', description='SQLite cache for text-to-vector responses')
    sub = parser.add_subparsers(dest='command', required=True)

    get_cmd = sub.add_parser('get', help='look up a cached vector')
    get_cmd.add_argument('text', help='text to look up, or - to read stdin')
    get_cmd.add_argument('--db', default='cache.db', help='SQLite database path')

    put_cmd = sub.add_parser('put', help='store a vector for text')
    put_cmd.add_argument('text', help='text to cache, or - to read stdin')
    put_cmd.add_argument('vector', help='JSON array of numbers')
    put_cmd.add_argument('--db', default='cache.db', help='SQLite database path')

    stats_cmd = sub.add_parser('stats', help='show cache totals')
    stats_cmd.add_argument('--db', default='cache.db', help='SQLite database path')
    return parser

def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    conn = connect(args.db)
    try:
        if args.command == 'get':
            text = _read_text_arg(args.text)
            if not text:
                parser.error('text must not be empty')
            hit = get_vector(conn, text)
            if hit is None:
                print('cache miss', file=sys.stderr)
                return 1
            print(json.dumps(hit, ensure_ascii=False))
            return 0
        if args.command == 'put':
            text = _read_text_arg(args.text)
            if not text:
                parser.error('text must not be empty')
            try:
                vector = parse_vector(args.vector)
            except ValueError as exc:
                print(f'invalid vector: {exc}', file=sys.stderr)
                return 2
            print(json.dumps(put_vector(conn, text, vector), ensure_ascii=False))
            return 0
        if args.command == 'stats':
            print(json.dumps(cache_stats(conn), ensure_ascii=False))
            return 0
    finally:
        conn.close()
    parser.error('unknown command')
    return 2

if __name__ == '__main__':
    raise SystemExit(main())
