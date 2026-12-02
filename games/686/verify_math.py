"""Offline verification of the 1840 / JILI 686 math handoff. No network or credentials."""
import copy
import hashlib
import json
from pathlib import Path
import math_adapter as adapter


def verify():
    root = Path(__file__).resolve().parent
    report = json.loads((root / 'math_handoff_validation.json').read_text())
    files = sorted((root / 'math').glob('*.json'))
    assert len(files) == report['math_files'] == 98
    assert {p.name for p in files} == set(report['math_sha256'])
    assert (root / 'math_686.proto').read_text() == adapter.proto_text()
    for path in files:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == report['math_sha256'][path.name], path.name
        obj = json.loads(path.read_text())
        assert obj['roundIndexV2'] == path.stem
        raw = adapter.math_to_wire(obj)
        assert raw == bytes(obj['_wire']), path.name
        assert adapter.clean(adapter.wire_to_math(raw)) == adapter.clean(obj), path.name
        request = obj['spinReq']
        assert adapter.encode_message(request, 'SpinReq') == bytes(request['_wire'])
    obj = json.loads(files[0].read_text())
    edited = copy.deepcopy(obj)
    edited['data']['TotalWin'] += 3000
    assert adapter.wire_to_math(adapter.math_to_wire(edited))['totalWin'] == edited['data']['TotalWin']
    edited['totalWin'] = edited['data']['TotalWin'] + 3000
    for invalid in (edited, dict(obj, unexpected=1)):
        try:
            adapter.math_to_wire(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid edit accepted')
    try:
        adapter.wire_to_math(bytes(obj['_wire']) + adapter.field(99, 0, adapter.varint(1)))
    except ValueError:
        pass
    else:
        raise AssertionError('Unknown wire field accepted')
    print('PASS: 98 math files, SHA256, full payload/request round-trip, proto/schema and edit checks')


if __name__ == '__main__':
    verify()
