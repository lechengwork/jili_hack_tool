"""Fetch the current original bootstrap into one isolated 644 login.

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
        raise ValueError('Refresh requires an isolated 644 session')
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
        html = fetch('gme/').decode('utf-8')
        match = re.search(r"System.import\(['\"]\./([^'\"]+\.js)['\"]\)", html)
        if not match:
            raise ValueError('Current entry bootstrap unresolved')
        index = fetch('gme/' + match[1]).decode('utf-8')
        for script in re.findall(r'<script[^>]+src="([^"?]+)"', html):
            if script.startswith(('src/', './src/')):
                fetch('gme/' + script.removeprefix('./'))
        applications = set(re.findall(r"['\"]\./(application\.[A-Za-z0-9_-]+\.js)['\"]", index))
        if len(applications) != 1:
            raise ValueError('Current application unresolved')
        app = fetch('gme/' + applications.pop()).decode('utf-8')
        settings_paths = set(re.findall(r'src/settings\.[A-Za-z0-9_-]+\.json', app))
        if len(settings_paths) != 1:
            raise ValueError('Current settings unresolved')
        settings = json.loads(fetch('gme/' + settings_paths.pop()))
        version = settings['assets']['bundleVers']['main']
        if not re.fullmatch(r'[0-9a-f]+', version):
            raise ValueError('Invalid main version')
        config = json.loads(fetch('gme/assets/main/config.' + version + '.json'))
        if config.get('name') != 'main':
            raise ValueError('Unexpected main bundle')
        carrier = 'gme/assets/main/index.' + version + '.js'
        fetch(carrier)
        # The import map pins the engine; do not reuse the archived 3.6 engine.
        maps = [p for p in files if re.fullmatch(r'gme/src/import-map\.[A-Za-z0-9_-]+\.json', p)]
        if len(maps) != 1:
            raise ValueError('Current engine import map unresolved')
        engine = json.loads((static / maps[0]).read_text())['imports']['cc']
        engine = 'gme/' + engine.removeprefix('./../')
        if not re.fullmatch(r'gme/cocos-js/cc\.[A-Za-z0-9_-]+\.js', engine):
            raise ValueError('Unexpected engine path')
        fetch(engine)
        report = {'provider_game_id': 644, 'origin': profile['origin'], 'entry_path': '/gme/',
                  'source': 'fresh upstream entry, application, settings and main',
                  'main_version': version, 'carrier': carrier, 'carrier_sha256': files[carrier]['sha256'],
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
    print('644 current main=%s engine=%s; isolated original bootstrap refreshed' % (
        report['main_version'], report['engine_version']))
