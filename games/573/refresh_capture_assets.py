"""Refresh current UAT bootstrap into THIS login's isolated static directory."""
import hashlib
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import urllib.request
from urllib.parse import urlsplit
from capture_profile import launch_profile

HERE = Path(__file__).resolve().parent


def refresh(launch, cache_session=None):
    profile = launch_profile(launch)
    session = Path(launch['capture_session'])
    static = session / 'static'
    manifest = {}

    def fetch(relative):
        if not re.fullmatch(r'[A-Za-z0-9_./-]+', relative) or '..' in relative.split('/'):
            raise ValueError('Invalid asset path')
        request = urllib.request.Request(profile['origin'] + '/' + relative,
                                         headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(request, timeout=25) as response:
            if response.status != 200 or urlsplit(response.url).hostname != profile['document_host']:
                raise ValueError('Unexpected asset destination')
            data = response.read(32 * 1024**2 + 1)
            if len(data) > 32 * 1024**2:
                raise ValueError('Asset exceeds size limit')
            mime = response.headers.get('Content-Type', '')
        target = static / (relative + 'index.html' if relative.endswith('/') else relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        manifest[relative] = {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'mime': mime}
        return data

    html = fetch('rc2/').decode('utf-8')
    bootstrap = re.search(r"System.import\('\./([^']+\.js)'\)", html)
    if not bootstrap:
        raise ValueError('Unrecognized current entry bootstrap')
    index = fetch('rc2/' + bootstrap[1]).decode('utf-8')
    for script in re.findall(r'<script[^>]+src="([^"?]+)"', html):
        if script.startswith(('src/', './src/')):
            fetch('rc2/' + script.removeprefix('./'))
    for application in re.findall(r"['\"]\./(application\.[a-zA-Z0-9_-]+\.js)['\"]", index):
        app = fetch('rc2/' + application).decode('utf-8')
        for settings in set(re.findall(r'src/settings\.[a-zA-Z0-9_-]+\.json', app)):
            setting = json.loads(fetch('rc2/' + settings))
            main = setting['assets']['bundleVers']['main']
            fetch('rc2/assets/main/config.' + main + '.json')
            fetch('rc2/assets/main/index.' + main + '.js')
    versions = json.loads(fetch('astarte2/3.8/web-mobile/assets/versions.json'))
    version = versions['bundle.js']
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', version):
        raise ValueError('Invalid current SDK version')
    fetch('astarte2/3.8/web-mobile/src/chunks/bundle.' + version + '.js')
    carriers = [p for p in manifest if re.fullmatch(r'rc2/assets/main/index\.[a-zA-Z0-9_-]+\.js', p)]
    if len(carriers) != 1:
        raise ValueError('Current game codec carrier unresolved')
    codec = session / 'codec'
    codec.mkdir(exist_ok=True)
    carrier = static / carriers[0]
    commands = [
        ['node','--max-old-space-size=384',str(HERE/'analysis/decode_strings.cjs'),str(carrier),str(codec/'main.decoded.js')],
        ['node','--max-old-space-size=384',str(HERE/'analysis/extract_codec.cjs'),str(codec/'main.decoded.js'),str(codec/'rcProto2.factory.js')],
        ['node','--max-old-space-size=192',str(HERE/'analysis/verify_current_codec.cjs'),str(codec/'rcProto2.factory.js'),str(session/'codec_validation.json'),str(carrier)],
    ]
    for command in commands:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=90)
        if completed.returncode:
            (session/'codec_error.txt').write_text(completed.stderr)
            raise ValueError('Current codec validation failed; source retained, math blocked')
    reused = []
    if cache_session:
        cache_session = Path(cache_session).resolve()
        old = json.loads((cache_session / 'frontend_refresh.json').read_text())
        if old['origin'] != profile['origin'] or old['sdk_version'] != version:
            raise ValueError('Refusing cache from another brand or SDK version')
        # Same origin alone is insufficient: compare freshly obtained game
        # configuration/code with the exact cached bytes before reuse.
        main_paths = [p for p in manifest if p.startswith('rc2/assets/main/')]
        if len(main_paths) != 2:
            raise ValueError('Cannot verify current game build for asset reuse')
        for relative in main_paths:
            cached = cache_session / 'static' / relative
            if hashlib.sha256(cached.read_bytes()).hexdigest() != manifest[relative]['sha256']:
                raise ValueError('Current game build differs from asset cache')
        evidence = []
        path = cache_session / 'asset_sources.jsonl'
        if path.exists():
            evidence = [json.loads(line) for line in path.read_text().splitlines() if line]
        for item in evidence:
            relative = item['path']
            if item['origin'] != profile['origin'] or not re.fullmatch(r'[A-Za-z0-9_./-]+', relative):
                continue
            if '..' in relative.split('/') or not re.search(r'\.[0-9a-f]{5,}(?:[./]|$)', relative):
                continue
            source = cache_session / 'static' / relative
            destination = static / relative
            if destination.exists():
                continue
            if hashlib.sha256(source.read_bytes()).hexdigest() != item['sha256']:
                raise ValueError('Asset cache hash mismatch')
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            reused.append(item)
        with (session / 'asset_sources.jsonl').open('a') as output:
            for item in reused:
                output.write(json.dumps({**item, 'cache_source_session': str(cache_session)}) + '\n')
    report = {'brand': profile['brand'], 'origin': profile['origin'], 'sdk_version': version,
              'source': 'fresh upstream entry and version manifest', 'files': manifest,
              'verified_same_build_cached_assets': len(reused),
              'archive_sdk_patch_applied': False, 'complete_asset_audit': False}
    (session / 'frontend_refresh.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--reuse-session', type=Path)
    args = ap.parse_args()
    launch = json.loads((HERE / 'login_session.local.json').read_text())
    report = refresh(launch, args.reuse_session)
    print('Refreshed current %s SDK %s into isolated login assets (%d bootstrap files)' % (
        report['brand'], report['sdk_version'], len(report['files'])))
