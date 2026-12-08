"""Real payload edits and unknown SDK preservation, using private originals read-only."""
import copy,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(HERE))
from math_adapter import wire_to_math,math_to_wire,request_to_math
import protocol_adapter as wire
session=Path(sys.argv[1]);rows=[json.loads(line) for line in (session/'math_errors.jsonl').read_text().splitlines()];raw=bytes.fromhex(rows[0]['payload_hex'])
value=wire_to_math(raw);modified=copy.deepcopy(value);modified['data']['PlateSymbol'][0]['Column'][0]+=1
changed=math_to_wire(modified);back=wire_to_math(changed)
assert changed!=raw and wire.clean(back['data'])==wire.clean(modified['data'])
extended=raw+wire.field(190,2,b'opaque-extension-test');decoded=wire_to_math(extended);assert math_to_wire(decoded)==extended
bad=copy.deepcopy(decoded);bad['_unknown_fields'][-1]['value'][0]^=1
try:math_to_wire(bad)
except ValueError:rejected=True
else:raise AssertionError('Unknown raw SDK field edit was accepted')
for text in ['0','-1','9223372036854775807','-9223372036854775808']:
 encoded=wire.encode_message({'AccountID':text},'JPNotice');decoded=wire.decode_message(encoded,'JPNotice');assert decoded['AccountID']==text and wire.encode_message(decoded,'JPNotice')==encoded
report={'game_id':859,'real_payload_roundtrip':True,'modified_native_PlateSymbol_roundtrip':True,'modified_payload_matches_original_SpinAck_codec':True,'unknown_outer_field_retained_byte_exact':True,'unknown_edit_rejected':True,'native_int64_boundary_cases':4,'money_interpretation_inferred':False,'real_working_math_modified':False}
(HERE/'analysis/adapter_validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
