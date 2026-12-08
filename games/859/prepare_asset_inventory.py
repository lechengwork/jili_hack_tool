"""Inventory current captured public manifests; no downloads or browser."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'routex'));from asset_audit import audit
report=audit(HERE/'static')
(HERE/'asset_validation_initial.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'game_id':859,'counts':report['counts'],'uncovered':len(report['uncovered']),'errors':report['errors'],'complete_acceptance_passed':False}))
