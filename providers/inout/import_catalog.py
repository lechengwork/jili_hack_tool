#!/usr/bin/env python3
"""Refresh the public INOUT catalogue without launching games."""
import argparse, hashlib, json, re, subprocess, tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parent
URL='https://inout.games/en/games'
def curl(url, headers=()):
    cmd=['curl','-fsSL','--max-time','40']
    for h in headers:cmd+=['-H',h]
    return subprocess.check_output(cmd+[url])
def refresh():
    html=curl(URL).decode()
    # Anonymous site session is transient and must not be saved to the catalogue.
    m=re.search(r'initialSession\\":\{\\"token\\":\\"([^"\\]+)',html)
    if not m:raise ValueError('Official anonymous session not found')
    all_games=[]; offset=0; total=None; raw_pages=[]
    with tempfile.TemporaryDirectory() as td:
        h=Path(td)/'headers';h.write_text('Authorization: Token '+m[1]+'\n');h.chmod(0o600)
        while True:
            url=f'https://inout.games/api/client/v1/games/?limit=100&offset={offset}&is_active=true&is_creative_stand=false&ordering=-published_at'
            raw=curl(url,['@'+str(h)]);d=json.loads(raw)
            if total is None:total=d['count']
            if total!=d['count']:raise ValueError('Catalogue changed during pagination; retry')
            raw_pages.append(d);all_games.extend(d['results'])
            if not d['next']:break
            if not d['results']:raise ValueError('Empty pagination')
            offset+=len(d['results'])
    if len(all_games)!=total:raise ValueError('Incomplete catalogue')
    save_catalog(all_games,raw_pages)
def save_catalog(items,raw_pages):
    ids=set();codes=set();games=[]
    for g in items:
        code=g['game_mode'];gid=g['id']
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',code) or gid in ids or code in codes:raise ValueError('Invalid/duplicate code or id')
        ids.add(gid);codes.add(code)
        ep=ROOT/'games'/code/'identity_validation.json'
        evidence=json.loads(ep.read_text()) if ep.exists() else {}
        verified=evidence.get('provider')=='INOUT' and evidence.get('code')==code and evidence.get('official_catalog_id')==gid and evidence.get('verified') is True
        games.append(dict(provider='INOUT',code=code,name=g['title'],name_en=g['title'],official_catalog_id=gid,platform_id=None,runtime_verified=verified,type=g['game_type'],coming_soon=g['is_coming_soon'],page_url=f'https://inout.games/en/game/{code}',icon_url=(g.get('image') or {}).get('url'),mapping_source='Official game_mode'))
    raw=json.dumps(raw_pages,ensure_ascii=False,indent=2)+'\n'
    (ROOT/'sources').mkdir(exist_ok=True)
    atomic(ROOT/'sources/official-catalog.json',raw)
    atomic(ROOT/'games.json',json.dumps(games,ensure_ascii=False,indent=2)+'\n')
    atomic(ROOT/'catalog_meta.json',json.dumps(dict(provider='INOUT',source_url=URL,source_type='official public catalogue',source_filter='is_active=true; is_creative_stand=false',imported_at=datetime.now(ZoneInfo('Asia/Taipei')).isoformat(timespec='seconds'),count=len(games),source_sha256=hashlib.sha256(raw.encode()).hexdigest(),selected_game='megablock',mapping_note='Official catalogue IDs are not CMS platform IDs. runtime_verified requires per-game identity evidence; scope is official free Demo.'),ensure_ascii=False,indent=2)+'\n')
    print(f'INOUT: {len(games)} games')
def atomic(path,text):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(text,encoding='utf-8');tmp.replace(path)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-json',type=Path);a=p.parse_args()
    if a.source_json:
        d=json.loads(a.source_json.read_text());pages=d if isinstance(d,list) else [d];save_catalog([g for page in pages for g in page['results']],pages)
    else:refresh()
