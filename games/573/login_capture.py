"""Create a fresh 573 login without changing shared config or reusing keys."""
import json
import argparse
import uuid
from datetime import datetime
import sys
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
import jili_login
from capture_profile import launch_profile

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', type=Path, default=HERE / 'capture_config.brl.local.json')
    args = ap.parse_args()
    config = json.loads(args.config.read_text())
    currency = config['capture_currency']
    jili_login.CONFIG_PATH = args.config
    result = jili_login.login('573', verbose=False)
    result['capture_currency'] = currency
    pending = HERE / 'pending_launch.local.json'
    pending.touch(mode=0o600, exist_ok=True)
    pending.chmod(0o600)
    pending.write_text(json.dumps(result) + '\n')
    profile = launch_profile(result)
    session = HERE / 'webcap' / (datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8])
    session.mkdir(parents=True, mode=0o700)
    result['capture_session'] = str(session)
    for name, value in [('launch.local.json', result), ('source.json', profile)]:
        path = session / name
        path.touch(mode=0o600)
        path.write_text(json.dumps(value, ensure_ascii=False) + '\n')
    target = HERE / 'login_session.local.json'
    temporary = target.with_name('login_session.pending.local.json')
    temporary.touch(mode=0o600, exist_ok=True)
    temporary.chmod(0o600)
    temporary.write_text(json.dumps(result, ensure_ascii=False) + '\n')
    temporary.replace(target)
    pending.unlink()
    print('LoginGame OK player=%s currency=%s brand=%s gameID=573 session=%s' % (
        result['player_id'], currency, profile['brand'], session))
