#!/usr/bin/env python3
"""Revalidate and summarize existing captures; never starts games."""
import json,hashlib
from pathlib import Path
from decimal import Decimal
from collections import Counter
from live_export import export_session,atomic,dump
from math_adapter import loads,math_round_to_wire,rewrite
ROOT=Path(__file__).resolve().parent

def finish():
    session_reports={}
    for p in (ROOT/'sessions').iterdir():
        if p.is_dir() and (p/'application.private.jsonl').exists():session_reports[p.name]=export_session(p)
    if any(r['errors'] or r['conflicts'] for r in session_reports.values()):raise ValueError('Session export errors/conflicts')
    paths=[p for p in (ROOT/'math').glob('*.json') if p.name!='schema.json'];rounds=[loads(p.read_text()) for p in paths]
    checks=[]
    for p,m in zip(paths,rounds):
        assert p.stem==m['round_id']==m['server_round_id'] and m['complete']
        w=loads((ROOT/'wire'/p.name).read_text());encoded=math_round_to_wire(m,w)
        assert all(x['request_json']==y['request_json'] and x['response_json']==y['response_json'] for x,y in zip(encoded,w['exchanges']))
        f=m['fairness'];assert hashlib.sha512(f['serverSeed'].encode()).hexdigest()==f['hashedServerSeed']
        checks.append({'round_id':m['round_id'],'exchanges':len(encoded),'byte_roundtrip':True,'server_seed_sha512':True})
    # Revalidate complete read-only application ACKs too; they are not game samples.
    read_only=0
    for p in (ROOT/'sessions').iterdir():
        a=p/'application.private.jsonl'
        if not a.exists():continue
        for l in a.read_text().splitlines():
            x=loads(l)
            for key in ['request_json','response_json']:assert rewrite(x[key],loads(x[key]))==x[key]
            read_only+=1
    report={'game_mode':'chicken-road-new-year','source':'official free Demo','currency':'USD','complete_rounds':len(rounds),'outcomes':dict(Counter(('win' if m['data']['isWin'] else 'lose') for m in rounds)),'difficulties':dict(Counter(m['data']['difficulty'] for m in rounds)),'bet_total':str(sum((Decimal(str(m['spinReq']['payload']['betAmount'])) for m in rounds),Decimal(0))),'return_total':str(sum((Decimal(m['data']['winAmount']) for m in rounds),Decimal(0))),'game_exchanges':sum(x['exchanges'] for x in checks),'all_application_exchanges_revalidated':read_only,'rounds':checks,'session_reports':session_reports,'limitations':['10 demo rounds are not an RTP estimate or probability distribution.','Only USD 0.12 and captured step/cashout paths verified.','No bonus/auto-play/promotion/disconnect-in-round/Windows/real-platform validation.','SHA512(serverSeed) matches history hashedServerSeed; combinedHash algorithm and pre-bet commitment were not observed. No application signature in game ACKs.']}
    atomic(ROOT/'capture_validation.json',dump(report));print(json.dumps({k:v for k,v in report.items() if k not in ['rounds','session_reports']},ensure_ascii=False))
if __name__=='__main__':finish()
