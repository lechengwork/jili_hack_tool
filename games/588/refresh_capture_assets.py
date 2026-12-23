"""Fetch the current original bootstrap into one isolated 588 login.

Never copy an old entry/settings/SDK manifest across builds. Captured assets are
fetched on demand from this document origin; math still requires codec proof.
"""
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import requests
from capture_profile import launch_profile

HERE = Path(__file__).resolve().parent


def refresh(launch):
    profile = launch_profile(launch)
    session = Path(launch['capture_session']).resolve()
    if session.parent != HERE / 'webcap':
        raise ValueError('Refresh requires an isolated 588 session')
    if (session / 'capture.claim').exists():
        raise ValueError('Capture session already consumed; obtain a fresh login before refresh')
    static = session / 'static'
    files = {}
    client = requests.Session()

    def fetch(relative):
        if not re.fullmatch(r'[A-Za-z0-9_./-]+', relative) or '..' in relative.split('/'):
            raise ValueError('Invalid bootstrap path')
        response = client.get(profile['origin'] + '/' + relative, timeout=25,
                              headers={'Cache-Control': 'no-cache'}, stream=True)
        try:
            response.raise_for_status()
            if urlsplit(response.url).scheme != 'https' or urlsplit(response.url).netloc != profile['document_host']:
                raise ValueError('Unexpected bootstrap origin')
            data = bytearray()
            for chunk in response.iter_content(65536):
                data.extend(chunk)
                if len(data) > 32 * 1024**2:
                    raise ValueError('Bootstrap exceeds size limit')
            data = bytes(data)
            mime = response.headers.get('Content-Type', '')
        finally:
            response.close()
        if not data or data.lstrip().lower().startswith(b'<!doctype html') and not relative.endswith('/'):
            raise ValueError('Invalid bootstrap content: ' + relative)
        path = relative + 'index.html' if relative.endswith('/') else relative
        target = static / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        files[path] = {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'mime': mime}
        return data

    try:
        html = fetch('fullhouse9/').decode('utf-8')
        match = re.search(r"System.import\(['\"]\./([^'\"]+\.js)['\"]\)", html)
        if not match:
            raise ValueError('Current entry bootstrap unresolved')
        index = fetch('fullhouse9/' + match[1]).decode('utf-8')
        for script in re.findall(r'<script[^>]+src="([^"?]+)"', html):
            if script.startswith(('src/', './src/')):
                fetch('fullhouse9/' + script.removeprefix('./'))
        applications = set(re.findall(r"['\"]\./(application\.[A-Za-z0-9_-]+\.js)['\"]", index))
        if len(applications) != 1:
            raise ValueError('Current application unresolved')
        app = fetch('fullhouse9/' + applications.pop()).decode('utf-8')
        settings_paths = set(re.findall(r'src/settings\.[A-Za-z0-9_-]+\.json', app))
        if len(settings_paths) != 1:
            raise ValueError('Current settings unresolved')
        settings = json.loads(fetch('fullhouse9/' + settings_paths.pop()))
        # Dec 2026 build moved game code from the game bundle into main; keep both.
        versions, carriers = {}, {}
        for bundle in ('main', 'game'):
            version = settings['assets']['bundleVers'][bundle]
            if not re.fullmatch(r'[0-9a-f]+', version):
                raise ValueError('Invalid ' + bundle + ' version')
            config = json.loads(fetch('fullhouse9/assets/' + bundle + '/config.' + version + '.json'))
            if config.get('name') != bundle:
                raise ValueError('Unexpected ' + bundle + ' bundle')
            versions[bundle] = version
            carriers[bundle] = 'fullhouse9/assets/' + bundle + '/index.' + version + '.js'
            fetch(carriers[bundle])
        # The import map pins the engine; do not reuse the archived 3.6 engine.
        maps = [p for p in files if re.fullmatch(r'fullhouse9/src/import-map\.[A-Za-z0-9_-]+\.json', p)]
        if len(maps) != 1:
            raise ValueError('Current engine import map unresolved')
        engine = json.loads((static / maps[0]).read_text())['imports']['cc']
        engine = 'fullhouse9/' + engine.removeprefix('./../')
        if not re.fullmatch(r'fullhouse9/cocos-js/cc\.[A-Za-z0-9_-]+\.js', engine):
            raise ValueError('Unexpected engine path')
        fetch(engine)
        report = {'provider_game_id': 588, 'origin': profile['origin'], 'entry_path': '/fullhouse9/',
                  'source': 'fresh upstream entry, application, settings and main',
                  'main_version': versions['main'], 'game_version': versions['game'],
                  'carriers': {name: {'path': path, 'sha256': files[path]['sha256']} for name, path in carriers.items()},
                  'engine_version': settings.get('CocosEngine'), 'files': files,
                  'reused_public_files': 0, 'complete_asset_audit': False,
                  'full_application_schema_verified': False}
        temporary = session / 'frontend_refresh.json.tmp'
        temporary.write_text(json.dumps(report, indent=2) + '\n')
        temporary.replace(session / 'frontend_refresh.json')
        return report
    finally:
        client.close()


if __name__ == '__main__':
    launch = json.loads((HERE / 'login_session.local.json').read_text())
    report = refresh(launch)
    print('588 current main=%s engine=%s; isolated original bootstrap refreshed' % (
        report['main_version'], report['engine_version']))
