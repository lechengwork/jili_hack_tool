#!/usr/bin/env python3
"""Export/revalidate Limbo+ captures; --watch is a passive live exporter."""
import argparse
import base64
import copy
import hashlib
import importlib.util
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
GAME = ROOT / 'games/ar1limboplus'
spec = importlib.util.spec_from_file_location('limbo_math', GAME / 'math_adapter.py')
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if path.exists() and path.read_text() == text:
        return
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(text)
    tmp.replace(path)


def export(session):
    log = session / 'exchanges.jsonl'
    if not log.exists():
        return {'rounds': 0, 'errors': []}
    currency = json.loads((session / 'game_config.private.json').read_text())['currencyOriginal'] if (session / 'game_config.private.json').exists() else None
    if currency is None:
        source = (session / 'game.html').read_text()
        currency = json.loads(re.search(r"gameConfig:\s*'([^']+)'", source).group(1))['currencyOriginal']
    rows = []
    errors, conflicts, rounds = [], [], []
    init = None
    active = None
    ledger = []
    for line in log.read_text().splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            errors.append({'error': 'Partial JSONL line; retry on next pass'})
            continue
        if not urlsplit(item['url']).path.endswith('/gameService'):
            continue
        req = base64.b64decode(item['request_body_b64'])
        resp = base64.b64decode(item['response_body_b64'])
        try:
            request, req_template = adapter.parse_wire(req)
            if item['status'] != 200:
                raise ValueError(f'HTTP {item["status"]}')
            response, resp_template = adapter.parse_wire(resp)
            if adapter.encode_wire(request, req_template) != req or adapter.encode_wire(response, resp_template) != resp:
                raise ValueError('Complete request/response byte round-trip failed')
            safe_req = {k: v for k, v in request.items() if k not in adapter.SECRET_FIELDS}
            if request.get('action') == 'doInit':
                init = {'spinReq': safe_req, 'data': response, 'template': resp_template}
            elif request.get('action') in ('doBet', 'doPlay'):
                doc, template = adapter.to_math(req, resp, currency)
                back_req, back_resp = adapter.from_math(doc, template)
                if back_req != req or back_resp != resp:
                    raise ValueError('Adapter complete payload byte round-trip failed')
                rid = str(doc['round_id'])
                if not re.fullmatch(r'[0-9]+', rid):
                    raise ValueError('Invalid round ID for filename')
                template = adapter.sanitize_template(template)
                active = {'round_id': rid, 'doc': doc, 'template': template,
                          'wire_sha256': hashlib.sha256(resp).hexdigest(), 'seq': item['seq']}
                rounds.append(active)
                ledger.append({'round_id': rid, 'seq': item['seq'], 'action': request['action'],
                               'request_sha256': hashlib.sha256(req).hexdigest(),
                               'response_sha256': hashlib.sha256(resp).hexdigest(),
                               'byte_roundtrip': True})
            elif request.get('action') == 'doCollect':
                if active is None or active['doc']['data'].get('na') != 'c':
                    raise ValueError('Unpaired collect')
                active['doc']['settlement'] = {'spinReq': safe_req, 'data': response}
                active['template']['settlement_request'] = adapter.sanitize_template({'request': req_template})['request']
                active['template']['settlement_response'] = resp_template
                active = None
        except Exception as error:
            errors.append({'seq': item.get('seq'), 'error': str(error)})
    for round_ in rounds:
        rid, doc, template = round_['round_id'], round_['doc'], round_['template']
        original_path = session / 'math_original' / (rid + '.json')
        previous = json.loads(original_path.read_text()) if original_path.exists() else None
        target = GAME / 'math' / (rid + '.json')
        current = json.loads(target.read_text()) if target.exists() else None
        if current is not None and current != previous and current != doc:
            conflicts.append(rid)
        else:
            atomic(target, doc)
        atomic(original_path, doc)
        atomic(GAME / 'wire' / (rid + '.json'), template)
    if init:
        atomic(GAME / 'replay_data/init.json', init)
    report = {'session': session.name, 'currency': currency, 'rounds': len(rounds),
              'wins': sum(r['doc']['data']['tw'] > 0 for r in rounds),
              'collections': sum('settlement' in r['doc'] for r in rounds),
              'request_signatures': sorted({json.dumps({k: r['doc']['spinReq'][k] for k in ['action', 'c', 'l', 'inp']}, sort_keys=True) for r in rounds}),
              'full_payload_roundtrip': len(ledger), 'errors': errors,
              'edited_math_conflicts': conflicts, 'round_ids': [r['round_id'] for r in rounds]}
    atomic(GAME / 'capture_validation.json', report)
    atomic(session / 'roundtrip_ledger.json', ledger)
    if (GAME / 'capture_status.json').exists():
        status = json.loads((GAME / 'capture_status.json').read_text())
        status['math_rounds'] = len(rounds)
        atomic(GAME / 'capture_status.json', status)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session')
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    session = GAME / 'sessions' / (args.session or (GAME / 'sessions/latest.txt').read_text().strip())
    previous = None
    while True:
        report = export(session)
        signature = json.dumps(report)
        if signature != previous:
            print(json.dumps(report, ensure_ascii=False), flush=True)
            previous = signature
        if not args.watch:
            break
        time.sleep(1)


if __name__ == '__main__':
    main()
