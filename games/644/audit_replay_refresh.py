"""Inventory the pinned current frontend without changing production reports."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent.parent/'routex'))
from asset_audit import audit
if __name__=='__main__':
 root=HERE/'static';r=audit(root);out=HERE/'analysis/replay-refresh-21c8e/asset_inventory.json';out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'counts':r['counts'],'errors':r['errors'],'uncovered':len(r['uncovered']),'missing':sum(x['status']=='missing'for x in r['declarations'])}));print('first missing',json.dumps([x for x in r['declarations']if x['status']=='missing'][:4]))
