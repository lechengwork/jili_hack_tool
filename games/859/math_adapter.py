"""859 full signed SPIN application payload; original SpinAck codec checked per round.

Observed SDK f6 and request f1 keep raw fixed64 bit strings; no float/money interpretation is inferred. _wire is the established
lossless sidecar for unknown fields, original order and explicit default presence.
No 696 schema, odds, board rules or enum meanings are used.
"""
import json,os,signal,subprocess
from pathlib import Path
import protocol_adapter as wire
HERE=Path(__file__).resolve().parent
ORIGINAL_CODEC_CHECK=HERE/'analysis/check_payload.cjs'
wire.SCHEMA.update(json.loads((HERE/'math_schema.json').read_text()))

def original_check(data):
    process=subprocess.Popen(['node','--max-old-space-size=128',str(ORIGINAL_CODEC_CHECK)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        stdout,stderr=process.communicate(json.dumps({'payload_hex':data.hex()}),timeout=8)
        if process.returncode:raise ValueError('Original 859 codec check failed: '+stderr[:300])
        return json.loads(stdout)['data']
    finally:
        if process.poll() is None:
            process.kill();process.wait(timeout=3)

def wire_to_math(payload):
    payload=bytes(payload);out=wire.decode_message(payload,'SpinResult')
    rid=out['roundIndexV2']
    if not rid.isdigit() or not rid.endswith('859'):raise ValueError('Unexpected 859 round ID')
    custom=[v for n,w,v,raw in wire.records(payload) if n==1 and w==2]
    if len(custom)!=1:raise ValueError('Exactly one original SpinAck payload required')
    if original_check(custom[0])!=wire.clean(out['data']):raise ValueError('859 schema disagrees with original SpinAck decoder')
    if wire.encode_message(out,'SpinResult')!=payload:raise ValueError('Complete 859 application payload roundtrip failed')
    return out

def math_to_wire(value):
    if not isinstance(value,dict) or not str(value.get('roundIndexV2','')).isdigit() or not value['roundIndexV2'].endswith('859'):
        raise ValueError('Expected 859 round ID string')
    return wire.encode_message(value,'SpinResult')

def request_to_math(payload):
    value=wire.decode_message(bytes(payload),'SpinRequest')
    if wire.encode_message(value,'SpinRequest')!=bytes(payload):raise ValueError('Full 859 request roundtrip failed')
    return value
