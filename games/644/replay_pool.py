"""Exact captured 644 request pools; no inferred mode or bet normalization."""
import json
from pathlib import Path
from math_adapter import math_to_wire
HERE=Path(__file__).resolve().parent
class ReplayPool:
 def __init__(self,rows,source='math',math_dir=None,select=''):
  if source not in ('math','wire'):raise ValueError('Unsupported replay source')
  self.source=source;self.math_dir=Path(math_dir).resolve() if math_dir else HERE/'math'
  selected=set(select.split(',')) if select else None
  self.rows=sorted([r for r in rows if r['type']==0 and r['ret']==0 and (selected is None or r['round_id'] in selected)],key=lambda r:int(r['round_id']))
  if not self.rows or selected and selected!={r['round_id'] for r in self.rows}:raise ValueError('No samples or unknown selected round')
 def pools(self):
  result={}
  for row in self.rows:
   rid=row['round_id']
   if self.source=='wire':raw=bytes.fromhex(row['raw_hex'])
   else:
    value=json.loads((self.math_dir/(rid+'.json')).read_text())
    if value.get('roundIndexV2')!=rid:raise ValueError('Math file round identity changed: '+rid)
    raw=math_to_wire(value)
   result.setdefault(row['action_hex'],[]).append((rid,raw))
  return result
