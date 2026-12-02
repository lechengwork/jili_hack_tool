"""686 math adapter (Fortune Coins Unlimited Fortune, fcufProto).

Schema: field numbers/types from verified real SPIN payloads (analysis/wire_survey.py);
names from this game's own fcufProto string table, aligned to the sibling Fortune Coins
codec (573 rcProto2) where type and observed behaviour agree. The original 686 decode table
is Jscrambler-protected and was not read, so a few UFCoin fields stay neutral f<N>.
Evidence and gaps: math/INTERFACE.md.

Lossless rules (same engine as 573/664):
- `_wire` keeps the original bytes of every message; unchanged fields re-emit byte-exact.
- Edited named fields are re-encoded; contradictory TotalWin copies fail closed.
- Any field number not in the schema raises, so new fields never vanish silently.
"""
import json
import math
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME_SUFFIX = '686'


def _f(number, type_, repeated=False, name=None):
    return {'number': number, 'name': name or 'f%d' % number, 'type': type_, 'repeated': repeated}


SCHEMA = {
    'Envelope': [
        _f(1, 'SpinAck', name='data'), _f(2, 'opaque', name='service'),
        _f(3, 'double', name='totalWin'), _f(6, 'double', name='postMoney'),
        _f(20, 'uint64', name='roundIndexV2'), _f(23, 'SpinReq', name='spinReq')],
    'SpinReq': [_f(1, 'double', name='bet'), _f(23, 'Purchase', name='purchase'),
                _f(25, 'opaque', name='context')],
    'Purchase': [_f(1, 'int32'), _f(2, 'int32', name='selector'), _f(3, 'double', name='amount')],
    'SpinAck': [
        _f(1, 'RoundInfo', True, 'RoundQueue'), _f(2, 'double', name='BonusTotalWin'),
        _f(3, 'double', name='TotalWin'), _f(4, 'double', name='RTP'),
        _f(5, 'int32', name='LID'), _f(6, 'int32', name='RID'), _f(7, 'int32', name='AckType')],
    'RoundInfo': [
        _f(1, 'Column', True, 'Symbol'), _f(2, 'ColumnM', True, 'Mul'),
        _f(3, 'Column', True, 'FinalSymbol'), _f(4, 'ColumnM', True, 'FinalMul'),
        _f(5, 'AwardData', True, 'AwardDataVec'), _f(6, 'double', name='RoundWin'),
        _f(7, 'PotSymbol', True, 'PotList'), _f(8, 'int32', name='BonusRemainRound'),
        _f(9, 'int32', name='BonusTotalRound'), _f(10, 'bool', name='GetBonus'),
        _f(11, 'int32', name='AwardTypeFlag'), _f(12, 'bool', name='MaxFlag'),
        _f(13, 'UFCoinResult', True, 'UFCoinResultVec')],
    'Column': [_f(1, 'int32', True, 'Col')],
    'ColumnM': [_f(1, 'double', True, 'Col')],
    'AwardData': [_f(1, 'int32', name='Atype'), _f(2, 'int32', name='Index'),
                  _f(3, 'int32', name='Symbol'), _f(4, 'int32', name='Pos'),
                  _f(5, 'double', name='Mul'), _f(6, 'double', name='Win')],
    'PotSymbol': [_f(1, 'int32', name='Pos'), _f(2, 'int32', name='Symbol'), _f(3, 'double', name='Mul')],
    # UFCoin* are 686-only. Names confirmed by replay screen tests / data relations
    # (math/INTERFACE.md); f4/f5 of UFCoinResult are still unconfirmed and stay neutral.
    'UFCoinResult': [_f(1, 'int32', name='SourcePos'), _f(2, 'UFCoinRound', True, 'Rounds'),
                     _f(3, 'double', name='TotalMult'), _f(4, 'int32'), _f(5, 'int32'),
                     _f(6, 'UFCoinPosition', True, 'Coins')],
    'UFCoinRound': [_f(1, 'int32', name='RemainRounds'), _f(2, 'int32', name='UnlockedStage'),
                    _f(3, 'UFCoinPosition', True, 'NewCoins'), _f(4, 'UFCoinPosition', True, 'FakeCoins')],
    'UFCoinPosition': [_f(1, 'int32', name='Col'), _f(2, 'int32', name='Row'),
                       _f(3, 'double', name='CoinID')],
}


def varint(value):
    if type(value) is not int or not -(1 << 63) <= value < (1 << 64):
        raise ValueError('Invalid integer')
    value &= (1 << 64) - 1
    out = bytearray()
    while value > 127:
        out.append((value & 127) | 128)
        value >>= 7
    return bytes(out) + bytes([value])


def read_varint(buf, pos):
    value = 0
    for shift in range(0, 70, 7):
        if pos >= len(buf):
            raise ValueError('Truncated varint')
        b = buf[pos]; pos += 1
        if shift == 63 and b > 1:
            raise ValueError('Varint overflow')
        value |= (b & 127) << shift
        if b < 128:
            return value, pos
    raise ValueError('Oversized varint')


def records(buf):
    pos = 0
    while pos < len(buf):
        start = pos
        tag, pos = read_varint(buf, pos)
        n, w = tag >> 3, tag & 7
        if not 0 < n < (1 << 29):
            raise ValueError('Invalid field number')
        if w == 0:
            v, pos = read_varint(buf, pos)
        elif w in (1, 5):
            end = pos + (8 if w == 1 else 4); v = buf[pos:end]; pos = end
        elif w == 2:
            size, pos = read_varint(buf, pos); end = pos + size; v = buf[pos:end]; pos = end
        else:
            raise ValueError('Unsupported wire type %s; original capture retained' % w)
        if pos > len(buf):
            raise ValueError('Truncated field')
        yield n, w, v, buf[start:pos]


def fields(buf):
    out = {}
    for n, w, v, _ in records(buf):
        if n in out:
            raise ValueError('Duplicate field %s' % n)
        out[n] = (w, v)
    return out


def field(n, w, v):
    return varint(n * 8 + w) + (varint(len(v)) + v if w == 2 else v)


def default(f):
    if f['repeated']:
        return []
    t = f['type']
    return ({} if t in SCHEMA else [] if t == 'opaque' else '0' if t == 'uint64'
            else False if t == 'bool' else 0)


def decode_scalar(v, w, t):
    expected = 2 if t in SCHEMA or t == 'opaque' else 1 if t == 'double' else 0
    if w != expected:
        raise ValueError('Unexpected wire type %s for %s' % (w, t))
    if t in SCHEMA:
        return decode_message(v, t)
    if t == 'opaque':
        return list(v)
    if t == 'double':
        value = struct.unpack('<d', v)[0]
        if not math.isfinite(value):
            raise ValueError('Non-finite double')
        return value
    if t == 'uint64':
        return str(v)
    if t == 'bool':
        return bool(v)
    if v >= 1 << 63:
        v -= 1 << 64
    if not -(1 << 31) <= v < (1 << 31):
        raise ValueError('int32 out of range')
    return v


def decode_message(buf, name):
    table = {f['number']: f for f in SCHEMA[name]}
    out = {f['name']: default(f) for f in table.values()}
    seen = set()
    for n, w, v, _ in records(buf):
        if n not in table:
            raise ValueError('Unknown field %s.%d (wire %d); raw retained' % (name, n, w))
        f = table[n]; t = f['type']; k = f['name']
        if n in seen and not f['repeated']:
            raise ValueError('Duplicate scalar %s.%s' % (name, k))
        seen.add(n)
        if f['repeated'] and t in ('double', 'int32', 'bool') and w == 2:
            pos = 0
            while pos < len(v):
                if t == 'double':
                    val = v[pos:pos + 8]; pos += 8; wt = 1
                    if pos > len(v):
                        raise ValueError('Truncated packed double')
                else:
                    val, pos = read_varint(v, pos); wt = 0
                out[k].append(decode_scalar(val, wt, t))
        else:
            val = decode_scalar(v, w, t)
            if f['repeated']:
                out[k].append(val)
            else:
                out[k] = val
    out['_wire'] = list(buf)
    return out


def clean(obj):
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items() if k != '_wire'}
    if isinstance(obj, list):
        return [clean(v) for v in obj]
    return obj


def byte_array(v):
    if not isinstance(v, list) or any(type(x) is not int or not 0 <= x <= 255 for x in v):
        raise ValueError('Expected integer array in range 0..255')
    return bytes(v)


def scalar(v, t):
    if t in SCHEMA:
        return 2, encode_message(v, t)
    if t == 'opaque':
        return 2, byte_array(v)
    if t == 'double':
        if type(v) not in (int, float) or not math.isfinite(v):
            raise ValueError('Expected finite number')
        return 1, struct.pack('<d', v)
    if t == 'uint64':
        if not isinstance(v, str) or not v.isdigit() or int(v) >= 1 << 64:
            raise ValueError('Expected uint64 string')
        return 0, varint(int(v))
    if t == 'bool':
        if type(v) is not bool:
            raise ValueError('Expected boolean')
        return 0, varint(int(v))
    if type(v) is not int or not -(1 << 31) <= v < (1 << 31):
        raise ValueError('Expected int32')
    return 0, varint(v)


def encode_message(obj, name):
    if not isinstance(obj, dict):
        raise ValueError('Expected message ' + name)
    schema = SCHEMA[name]; table = {f['number']: f for f in schema}
    if set(obj) - {f['name'] for f in schema} - {'_wire'}:
        raise ValueError('Unknown named field in ' + name)
    original = byte_array(obj.get('_wire', []))
    baseline = decode_message(original, name) if original else {}
    encoded = {}; unchanged = set()
    for f in schema:
        n, k, t = f['number'], f['name'], f['type']
        if k not in obj:
            continue
        v = obj[k]
        if k in baseline and clean(v) == clean(baseline[k]):
            unchanged.add(n)
        if f['repeated']:
            if not isinstance(v, list):
                raise ValueError('Expected repeated ' + k)
            vals = [scalar(x, t) for x in v]
            if t in ('int32', 'bool', 'double'):
                encoded[n] = field(n, 2, b''.join(x[1] for x in vals)) if vals else b''
            else:
                encoded[n] = b''.join(field(n, w, value) for w, value in vals)
        elif clean(v) != default(f):
            w, value = scalar(v, t); encoded[n] = field(n, w, value)
    result = bytearray(); emitted = set()
    original_records = list(records(original))
    original_numbers = {n for n, w, v, raw in original_records}
    for n, w, v, raw in original_records:
        # New non-default fields go in canonical numeric position; unchanged fields
        # (including explicit zeros / empty bytes) stay byte exact.
        for added in sorted(encoded):
            if added < n and added not in original_numbers and added not in emitted and added not in unchanged:
                result.extend(encoded[added]); emitted.add(added)
        if n in unchanged:
            if n not in emitted:
                result.extend(b''.join(r for m, _, _, r in original_records if m == n))
        elif n not in emitted:
            result.extend(encoded.get(n, b''))
        emitted.add(n)
    for n in sorted(encoded):
        if n not in emitted and n not in unchanged:
            result.extend(encoded[n])
    return bytes(result)


def wire_to_math(buf):
    out = decode_message(bytes(buf), 'Envelope')
    if not out['roundIndexV2'].endswith(GAME_SUFFIX):
        raise ValueError('Not a 686 round')
    if 23 not in fields(bytes(out['spinReq'].get('_wire', []))):
        out['spinReq'].pop('purchase', None)
    return out


def math_to_wire(obj):
    if not isinstance(obj.get('roundIndexV2'), str) or not obj['roundIndexV2'].endswith(GAME_SUFFIX):
        raise ValueError('Expected 686 round ID string')
    out = dict(obj)
    # Envelope totalWin equals data.TotalWin in every captured spin; keep the two in sync,
    # and fail closed on contradictory edits.
    original = decode_message(byte_array(obj.get('_wire', [])), 'Envelope') if obj.get('_wire') else {}
    previous = original.get('data', {}).get('TotalWin', 0)
    if original and original.get('totalWin', 0) == previous and 'data' in out:
        game_win = out['data'].get('TotalWin', 0); top_win = out.get('totalWin', 0)
        if game_win != top_win:
            if top_win == previous:
                out['totalWin'] = game_win
            elif game_win == previous:
                out['data'] = dict(out['data'], TotalWin=top_win)
            else:
                raise ValueError('Conflicting data.TotalWin and totalWin edits')
    if 'spinReq' in out:
        request = dict(out['spinReq'])
        raw = byte_array(request.get('_wire', []))
        if 'purchase' not in request and raw and 23 in fields(raw):
            request['purchase'] = decode_message(raw, 'SpinReq')['purchase']
        out['spinReq'] = request
    return encode_message(out, 'Envelope')


def proto_text():
    lines = ['syntax = "proto3";', 'package fcuf_686;',
             '// Field numbers from verified real wire data; names from the 686 fcufProto string table (see math/INTERFACE.md).']
    for name, fs in SCHEMA.items():
        lines.append('\nmessage %s {' % name)
        for f in fs:
            t = {'opaque': 'bytes'}.get(f['type'], f['type'])
            lines.append('  %s%s %s = %d;' % ('repeated ' if f['repeated'] else '', t, f['name'], f['number']))
        lines.append('}')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    import sys
    session = Path(sys.argv[1]) if len(sys.argv) > 1 else Path((HERE / 'current_session.txt').read_text().strip())
    ok = bad = 0
    for line in open(session / 'exchanges_ordered.jsonl'):
        d = json.loads(line)
        if d.get('type') != 0 or d.get('ret') != 0 or d.get('_sig_ok') is not True:
            continue
        payload = bytes(d['raw'])
        try:
            m = wire_to_math(payload)
            if math_to_wire(m) != payload:
                raise ValueError('byte mismatch')
            if math_to_wire(json.loads(json.dumps(m))) != payload:
                raise ValueError('JSON round-trip mismatch')
            ok += 1
        except Exception as e:
            bad += 1
            print('idx', d.get('idx'), type(e).__name__, e)
    print(json.dumps({'roundtrip_ok': ok, 'errors': bad}))
