#!/usr/bin/env python3
"""Lossless PP form payload <-> readable Limbo+ JSON, retaining unknown fields."""
import copy
import json
import math
import re
from decimal import Decimal
from urllib.parse import unquote_plus, quote_plus

SECRET_FIELDS = {'mgckey', 'sessionKey', 'sessionKeyV2', 'token'}
NUMBER = re.compile(r'^-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?$')
STRING_FIELDS = {'rid', 'symbol', 'action', 'na'}


def number(value):
    dec = Decimal(value.replace(',', ''))
    return int(dec) if dec == dec.to_integral_value() else float(dec)


def typed(key, value):
    if key == 'trail':
        result = {}
        for item in value.split(';'):
            name, sep, val = item.partition('~')
            if not sep or name in result:
                raise ValueError('Unknown or duplicate trail entry; retain raw exchange for analysis')
            result[name] = number(val) if NUMBER.fullmatch(val) else val
        return result
    if key not in STRING_FIELDS and NUMBER.fullmatch(value):
        # Large identifiers stay strings to avoid JS/JSON floating-point loss.
        return value if len(value.replace('-', '').split('.')[0]) > 15 else number(value)
    return value


def parse_wire(payload):
    text = payload.decode('utf-8')
    suffix = '\n' if text.endswith('\n') else ''
    if suffix:
        text = text[:-1]
    entries, values = [], {}
    for token in text.split('&'):
        raw_key, sep, raw_value = token.partition('=')
        if not sep:
            raise ValueError('Not a PP key=value payload')
        key, value = unquote_plus(raw_key), unquote_plus(raw_value)
        if key in values:
            raise ValueError(f'Duplicate protocol key: {key}')
        values[key] = typed(key, value)
        entries.append({'key': key, 'raw_key': raw_key, 'raw_value': raw_value,
                        'value': values[key]})
    return values, {'entries': entries, 'suffix': suffix}


def format_scalar(new, old):
    if isinstance(new, bool) or isinstance(new, (dict, list)) or new is None:
        raise ValueError('Expected finite number or protocol string')
    if isinstance(new, (int, float)):
        if isinstance(new, float) and not math.isfinite(new):
            raise ValueError('Non-finite number')
        dec = Decimal(str(new))
        # Preserve observed numeric scale/grouping; never silently round an edit.
        if NUMBER.fullmatch(old):
            decimals = len(old.split('.')[1]) if '.' in old else 0
            if dec.quantize(Decimal(1).scaleb(-decimals)) != dec:
                raise ValueError(f'Value exceeds observed precision ({decimals} decimals)')
            return format(dec, f'{"," if "," in old else ""}.{decimals}f')
        return str(new)
    if not isinstance(new, str) or any(c in new for c in ['&', '=', '\n', '\r', '%']):
        raise ValueError('Invalid protocol string')
    return new


def encode_wire(values, template, hidden=False):
    expected = {e['key'] for e in template['entries'] if not (hidden and e['key'] in SECRET_FIELDS)}
    if set(values) != expected:
        raise ValueError(f'Protocol fields changed: missing={expected-set(values)}, extra={set(values)-expected}')
    tokens = []
    for e in template['entries']:
        key = e['key']
        if hidden and key in SECRET_FIELDS:
            raw_value = e['raw_value']
        elif values[key] == e['value']:
            raw_value = e['raw_value']
        else:
            old = unquote_plus(e['raw_value'])
            if key == 'trail':
                if not isinstance(values[key], dict) or set(values[key]) != set(e['value']):
                    raise ValueError('Trail keys changed')
                value = ';'.join(name + '~' + format_scalar(values[key][name], val)
                                 for name, _, val in (item.partition('~') for item in old.split(';')))
            else:
                value = format_scalar(values[key], old)
            raw_value = quote_plus(value, safe='') if '%' in e['raw_value'] or '+' in e['raw_value'] else value
        tokens.append(e['raw_key'] + '=' + raw_value)
    return ('&'.join(tokens) + template['suffix']).encode('utf-8')


def to_math(request, response, currency):
    req, request_template = parse_wire(request)
    data, response_template = parse_wire(response)
    if req.get('symbol') != 'ar1limboplus' or req.get('action') not in ('doBet', 'doPlay'):
        raise ValueError('Not a Limbo+ wager result')
    if not all(k in data for k in ['rid', 'tw', 'trail', 'na']) or 'rm' not in data['trail']:
        raise ValueError('Incomplete or failed wager response')
    if data['na'] not in ('bt', 'c', 'p'):
        raise ValueError('Unobserved next action')
    doc = {'schema_version': 1, 'round_id': data['rid'], 'currency': currency,
           'spinReq': {k: v for k, v in req.items() if k not in SECRET_FIELDS},
           'data': data}
    return doc, {'request': request_template, 'response': response_template}


def from_math(doc, template):
    if doc.get('schema_version') != 1 or str(doc.get('round_id')) != str(doc['data'].get('rid')):
        raise ValueError('Schema or round identity mismatch')
    for key in ('c', 'l', 'inp'):
        value = doc['spinReq'].get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError(f'Invalid input {key}')
    if doc['spinReq']['symbol'] != 'ar1limboplus':
        raise ValueError('Wrong game')
    if not 105 <= doc['spinReq']['inp'] <= 1000000 or int(doc['spinReq']['inp']) != doc['spinReq']['inp']:
        raise ValueError('Target multiplier inp out of client range')
    for key in ['tw', 'w', 'balance', 'balance_cash', 'balance_bonus']:
        value = doc['data'].get(key)
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
            raise ValueError(f'Invalid result {key}')
    rm = doc['data']['trail'].get('rm')
    if not isinstance(rm, (int, float)) or isinstance(rm, bool) or not math.isfinite(rm) or rm < 0:
        raise ValueError('Invalid result multiplier')
    if 'settlement' in doc:
        settlement_from_math(doc, template)
    return encode_wire(doc['spinReq'], template['request'], hidden=True), encode_wire(doc['data'], template['response'])


def settlement_from_math(doc, template):
    settlement = doc['settlement']
    if settlement['spinReq'].get('action') != 'doCollect':
        raise ValueError('Invalid settlement action')
    return (encode_wire(settlement['spinReq'], template['settlement_request'], hidden=True),
            encode_wire(settlement['data'], template['settlement_response']))


def sanitize_template(template):
    result = copy.deepcopy(template)
    for entry in result['request']['entries']:
        if entry['key'] in SECRET_FIELDS:
            entry['value'] = 'LOCALMOCK'
            entry['raw_value'] = 'LOCALMOCK'
    return result


if __name__ == '__main__':
    from pathlib import Path
    root = Path(__file__).resolve().parent
    count = 0
    for path in sorted((root / 'math').glob('*.json')):
        doc = json.loads(path.read_text())
        template = json.loads((root / 'wire' / path.name).read_text())
        from_math(doc, template)
        count += 1
    print(f'Validated {count} math files; full byte checks are in finish_capture.py output')
