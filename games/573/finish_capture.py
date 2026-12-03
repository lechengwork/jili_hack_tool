"""Reverify complete captured lines; use the same exporter as live capture."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'routex'))
import decrypt_capture as dc
sys.path.insert(0, str(HERE))
from math_adapter import wire_to_math, math_to_wire
from live_math_573 import export_spin
from request_adapter import request_to_math
import fg5

def scan(session, offset=0):
    metadata = json.loads((session / 'source.json').read_text()) if (session / 'source.json').exists() else {}
    expected = metadata.get('expected_currency')
    proof = json.loads((session / 'codec_validation.json').read_text()) if (session / 'codec_validation.json').exists() else {}
    provenance = ({'currency': metadata['actual_currency'], 'brand': metadata['brand'],
                   'session': session.name, 'codec_carrier_sha256': proof['carrier_sha256']}
                  if expected and metadata.get('actual_currency') == expected and proof.get('ok') else None)
    key_path = session / 'key.json'
    source = session / 'exchanges.jsonl'
    stats = {'responses': 0, 'verified_success_spins': 0, 'published': 0, 'errors': 0, 'offset': offset}
    if not key_path.exists() or not source.exists():
        return stats
    key = bytes.fromhex(json.loads(key_path.read_text())['key'])
    with source.open('rb') as captured:
        captured.seek(offset)
        lines = captured.read().splitlines(keepends=True)
    for line in lines:
        if not line.endswith(b'\n'):
            break
        stats['offset'] += len(line)
        try:
            record = json.loads(line)
            decoded = dc.decrypt_response(bytes.fromhex(record['resp_body_hex']), key)
            decoded['idx'] = record.get('seq')
            stats['responses'] += 1
            if decoded.get('_sig_ok') is not True:
                raise ValueError('Response signature invalid')
            if decoded.get('type') == 0 and decoded.get('ret') == 0:
                if expected and metadata.get('actual_currency') != expected:
                    raise ValueError('Signed currency unconfirmed or mismatched; preserving raw without math')
                stats['verified_success_spins'] += 1
                request = fg5.parse_fields(bytes.fromhex(record['req_body_hex']))
                report = export_spin(decoded, HERE, session, wire_to_math, math_to_wire, provenance=provenance,
                                     input_math=request_to_math(request.get(2, b'')))
                stats['published' if report and report['ok'] else 'errors'] += 1
        except Exception as error:
            stats['errors'] += 1
            with (session / 'revalidation_errors.jsonl').open('a') as target:
                target.write(json.dumps({'error': str(error)}) + '\n')
    return stats

if __name__ == '__main__':
    session = Path((HERE / 'current_session.txt').read_text().strip())
    stats = scan(session)
    (session / 'validation.json').write_text(json.dumps(stats, indent=2) + '\n')
    print(json.dumps(stats))
