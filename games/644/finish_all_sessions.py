"""Reverify each closed THB session independently; never combine login keys."""
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sessions=[]
for session in sorted((HERE/'webcap').iterdir()):
 if not session.is_dir() or not (session/'key.json').exists() or not (session/'run_receipt.json').exists():continue
 receipt=json.loads((session/'run_receipt.json').read_text())
 if not receipt.get('stopped_at'):raise ValueError('Capture still active: '+session.name)
 subprocess.run([sys.executable,'-B',str(HERE/'finish_capture.py'),'--session',str(session)],check=True)
 report=json.loads((session/'validation.json').read_text());sessions.append({k:report[k] for k in ['session','currency','responses_reverified','successful_unique_rounds','errors','conflicts','independent_key_rederivation']})
ids={p.stem for p in (HERE/'math').glob('*.json') if p.stem.isdigit()}
report={'provider_game_id':644,'currency':'THB','sessions':sessions,'successful_unique_rounds':len(ids),'math_files':len(ids),'request_math_files':len(list((HERE/'request_math').glob('*.json'))),'complete_asset_audit':False,'replay_browser_validation':False,'windows_validation':False}
(HERE/'capture_validation_summary_20261204.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
