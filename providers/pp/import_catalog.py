#!/usr/bin/env python3
"""Import a PP-only CMS CSV export; never logs in or launches a game."""
import argparse
import csv
import hashlib
import io
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent


def import_catalog(path):
    raw = path.read_bytes()
    rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    required = {'id', 'game_platform', 'game_no', 'game_name_ch', 'game_name_en', 'game_type', 'enable_column'}
    if not rows or not required.issubset(rows[0]):
        raise ValueError('缺少 CMS 遊戲清單欄位或清單為空')
    if any(r['game_platform'] != 'PP' for r in rows):
        raise ValueError('請先在 CMS 篩選 PP，再匯出清單')
    games = []
    ids, codes = set(), set()
    for r in rows:
        pid, code = r['id'].strip(), r['game_no'].strip()
        if not pid.isdigit() or not code or pid in ids or code in codes:
            raise ValueError(f'缺少或重複 ID／代碼：{pid} / {code}')
        if r['enable_column'] not in ('True', 'False'):
            raise ValueError(f'未知啟用值：{pid}')
        ids.add(pid)
        codes.add(code)
        evidence_path = ROOT / 'games' / code / 'identity_validation.json'
        evidence = json.loads(evidence_path.read_text()) if evidence_path.exists() else {}
        verified = evidence.get('platform_id') == pid and evidence.get('code') == code and evidence.get('verified') is True
        games.append({
            'platform_id': pid, 'code': code,
            'name': r['game_name_ch'].strip() or r['game_name_en'].strip(),
            'name_en': r['game_name_en'].strip(), 'type': r['game_type'],
            'enabled': r['enable_column'] == 'True',
            'disabled_currencies': r.get('disable_currency', ''),
            'icon_url': r.get('icon', ''),
            'mapping_source': 'CMS game_no',
            'runtime_verified': verified,
        })
    meta = {
        'platform': 'PP', 'source_url': 'https://gamejar.cc/tools/system',
        'source_filter': 'game_platform=PP; all statuses',
        'source_file': path.name, 'source_sha256': hashlib.sha256(raw).hexdigest(),
        'imported_at': datetime.now(ZoneInfo('Asia/Taipei')).isoformat(timespec='seconds'),
        'count': len(games), 'enabled_count': sum(g['enabled'] for g in games),
        'mapping_note': 'PP code is CMS game_no; not yet checked against a launched game.',
    }
    # Validate the complete import before replacing any output. No runtime state is inferred.
    for name, value in [('games.json', games), ('catalog_meta.json', meta)]:
        temp = ROOT / (name + '.tmp')
        temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        temp.replace(ROOT / name)
    print(f'已匯入 {len(games)} 筆 PP 遊戲（啟用 {meta["enabled_count"]}）')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    import_catalog(parser.parse_args().csv)
