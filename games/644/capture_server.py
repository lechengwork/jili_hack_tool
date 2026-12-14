#!/usr/bin/env python3
"""644 THB capture with signature verification and immediate per-round math."""
import json
import os
from pathlib import Path
import ssl
import sys
import threading
import mimetypes
import hashlib
import urllib.request
from datetime import datetime
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from capture_profile import launch_profile
login_file = HERE / 'login_session.local.json'
launch = json.loads(login_file.read_text())
profile = launch_profile(launch)
SESSION = Path(launch['capture_session']).resolve()
if SESSION.parent != HERE / 'webcap' or not (SESSION / 'launch.local.json').is_file():
    raise ValueError('Capture requires its own fresh login session')
if (SESSION / 'capture.claim').exists():
    raise ValueError('Login session already consumed; obtain a fresh login instead of reusing keys')
STATIC = SESSION / 'static'
if not (SESSION / 'frontend_refresh.json').exists():
    raise ValueError('Refresh the current login frontend before capture')
from capture_codec import configure_codec, persist_capture_key
codec_proof = configure_codec(SESSION)
if not codec_proof.get('ok'):
    raise ValueError('644 original codec extraction required')
resume = None  # Every login gets independent random values and keys
resume_key = json.loads((Path(resume) / 'key.json').read_text()) if resume else None
os.environ.update({
    'STATIC': str(STATIC), 'HOST': '127.0.0.1',
    'PORT': '8644', 'TLS': '1', 'GAME_PATH': '/gme/',
    'VERBOSE': '1', 'CAPTURE': '1', 'INJECT_BUNDLE': '1', 'LIVE_DECODE': '1',
    'CAP_OUT': str(SESSION / 'exchanges.jsonl'),
    'GRV_OUT': str(SESSION / 'grv.jsonl'),
    'GRAB': str(SESSION / 'key.json'),
    'REPLAY': str(SESSION / 'unused-replay.jsonl'),
    'RESPONSES': str(SESSION / 'unused-responses.jsonl'),
    'INIT_SEQ': str(SESSION / 'unused-init.jsonl'),
    'ASSET_FALLBACK': '1',
    'ASSET_ORIGIN': profile['document_host'],
    'DOC_HOST': profile['document_host'], 'BE_HOST': profile['backend_host'],
    'GS_HOST': profile['game_host'], 'PLAT_HOST': profile['platform_host'],
})
sys.path.insert(0, str(ROOT / 'routex'))
import server
import decrypt_capture as dc
import fg5
server.SHARED_ROOT = server.STATIC_ROOT  # Never borrow another brand/build's shared cache.
server.WEBPAGE_REPORT_PATH = str(SESSION / 'webpage_report.jsonl')
sys.path.insert(0, str(HERE))
from live_math_644 import export_spin, format_status
from math_adapter import wire_to_math, math_to_wire, request_to_math
full_proof=json.loads((HERE/'analysis/first_spin_validation.json').read_text())
if not full_proof.get('full_request_and_application_roundtrip') or not full_proof.get('original_SpinAck_codec_verified'):
    raise ValueError('644 real full-payload verification required')
# Keep the existing wasm/grv hooks; capture the new game's endpoint.
# server has already selected capture_shim (real keys), not the offline mock shim.
server.WASM_SHIM = server.WASM_SHIM.replace('/fg5/req', '/gme/req')
if 'getRandomValues hooked' not in server.WASM_SHIM or 'patchBytes' in server.WASM_SHIM:
    raise RuntimeError('644 requires passive capture shim; refusing a mock key patch')
server.WASM_SHIM += '\n' + (HERE / 'capture_network.js').read_text()
lock = threading.Lock()
status = {'provider_game_id': 644, 'brand': profile['brand'],
          'expected_currency': profile['expected_currency'], 'actual_currency': None,
          'verified_responses': 0, 'verified_success_spins': 0, 'published': 0, 'errors': 0,
          'original_custom_codec_extracted': True, 'full_payload_roundtrip_enforced': True, 'sdk_field_semantics':'f6 and request f1 remain fixed64 bit strings; interpretation unconfirmed', 'mode':'immediate verified math'}

def save_status():
    temporary = SESSION / 'capture_status.json.tmp'
    temporary.write_text(json.dumps(status, indent=2) + '\n')
    temporary.replace(SESSION / 'capture_status.json')

save_status()
if resume_key:
    server._cap_key = bytes.fromhex(resume_key['key'])
    (SESSION / 'key.json').write_text(json.dumps(resume_key))
    (SESSION / 'resumed_from.txt').write_text(resume + '\n')


def asset_fallback(path):
    # The original fallback only permits fg5/. Also, its backend-host fallback
    # can return an empty JSON response for a missing asset. Use the document CDN only.
    rel = path.lstrip('/')
    dest = (STATIC / rel).resolve()
    if not rel.startswith(('gme/', 'astarte/', 'astarte2/', 'astarte3/', 'astarte4/', 'astarte5/', 'aeon/', 'astarte-aeon/', 'annin/', 'smallicon/')):
        return None
    if STATIC not in dest.parents:
        return None
    try:
        req = urllib.request.Request(profile['origin'] + '/' + rel,
                                     headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as response:
            if response.status != 200 or urlsplit(response.url).hostname != profile['document_host']:
                return None
            data = response.read(32 * 1024**2 + 1)
            if len(data) > 32 * 1024**2:
                raise ValueError('Asset exceeds limit')
            ctype = response.headers.get('Content-Type') or mimetypes.guess_type(rel)[0]
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and dest.read_bytes() != data:
            raise ValueError('Asset collision; existing bytes preserved')
        dest.write_bytes(data)
        with (SESSION / 'asset_sources.jsonl').open('a') as evidence:
            evidence.write(json.dumps({'path': rel, 'origin': profile['origin'],
                                       'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}) + '\n')
        print('[644 asset] %s %sB' % (path, len(data)), flush=True)
        if path.endswith('.js') and server.BUNDLE_TARGET in path:
            data = (server.WASM_SHIM + '\n;\n').encode('utf-8') + data
        return data, ctype or 'application/octet-stream'
    except Exception as error:
        print('[644 asset failed] %s: %s' % (path, error), flush=True)
        return None


server.origin_fetch_and_cache = asset_fallback

# The upstream HTML declares its charset after a >12 KB inline script. Browsers
# can default to a legacy encoding before that declaration and misread Unicode
# identifiers in shared bundles. Declare UTF-8 in the HTTP response as well.
_original_send = server.Handler._send

def send_utf8(self, status, data=b'', ctype='application/octet-stream', extra=None):
    if (ctype.startswith('text/') or 'javascript' in ctype or 'json' in ctype) and 'charset=' not in ctype:
        ctype += '; charset=utf-8'
    return _original_send(self, status, data, ctype, extra)

server.Handler._send = send_utf8


def live_decode(rec):
    with lock:
        req = fg5.parse_fields(bytes.fromhex(rec.get('req_body_hex') or ''))
        if server._cap_key is None:
            pub = req.get(4)
            if isinstance(pub, bytes):
                private = dc.find_priv(server._cap_grv, pub)
                if private:
                    server._cap_key = dc.shared_key(private)
                    # The game-specific decoder can derive the key before the
                    # shared collector does. Persist it for finish/watchers too.
                    persist_capture_key(SESSION,server._cap_key)
        if server._cap_key is None:
            return None
        d = dc.decrypt_response(bytes.fromhex(rec['resp_body_hex']), server._cap_key)
        if not d['_sig_ok']:
            raise ValueError('644 response signature verification failed')
        # Raw capture is durable before game-specific math export; never use the 696 codec.
        d['idx'] = rec.get('seq')
        d['kind'] = dc.kind_of(fg5.parse_fields(req.get(2, b'')))
        with (SESSION / 'exchanges_ordered.jsonl').open('a') as f:
            f.write(json.dumps(d, ensure_ascii=False) + '\n')
        status['verified_responses'] += 1
        if d['type'] == 1 and d['ret'] == 0:
            core = fg5.parse_fields(bytes(d['raw'])).get(1)
            if isinstance(core, bytes):
                currency = fg5.parse_fields(core).get(2)
                if isinstance(currency, bytes):
                    status['actual_currency'] = currency.decode('ascii', 'strict')
                    profile['actual_currency'] = status['actual_currency']
                    (SESSION / 'source.json').write_text(json.dumps(profile, indent=2) + '\n')
        result = None
        if d['type'] == 0 and d['ret'] == 0:
            status['verified_success_spins'] += 1
            if status['actual_currency'] != profile['expected_currency']:
                raise ValueError('Actual signed init currency unconfirmed or mismatched; no math exported')
            result=export_spin(d,HERE,SESSION,wire_to_math,math_to_wire,provenance={'currency':status['actual_currency'],'brand':profile['brand'],'session':SESSION.name,'codec_carrier_sha256':codec_proof['carrier_sha256']},input_math=request_to_math(req.get(2,b'')))
            status['published' if result and result.get('ok') else 'errors'] += 1
        save_status()
        math_status = format_status(result)
        return '[644 decode] seq=%s type=%s ret=%s payload=%sB signature=OK' % (
            d['idx'], d['type'], d['ret'], d['len']) + math_status


def guarded_decode(rec):
    try:
        return live_decode(rec)
    except Exception as error:
        with lock:
            status['errors'] += 1
            save_status()
        with (SESSION / 'decode_errors.jsonl').open('a') as target:
            target.write(json.dumps({'seq': rec.get('seq'), 'error': str(error)}) + '\n')
        raise

server._live_decode = guarded_decode

class CaptureHandler(server.Handler):
    def do_POST(self):
        if urlsplit(self.path).path == '/__capture_net__':
            body = json.loads(self._read_body())
            # Only diagnostics generated by this game-specific passive shim.
            record = {k: body[k] for k in ('host','path','method','transport','status','error','result','content_type','content_length','json_parse_error','diagnostic_error') if k in body}
            record['observed_at'] = datetime.now().astimezone().isoformat()
            with (SESSION / 'network_status.jsonl').open('a') as evidence:
                evidence.write(json.dumps(record) + '\n')
            return self._send(200, b'{}', 'application/json')
        return super().do_POST()

if __name__ == '__main__':
    from http.server import ThreadingHTTPServer
    ThreadingHTTPServer.request_queue_size = 128
    httpd = ThreadingHTTPServer(('127.0.0.1', 8644), CaptureHandler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(str(ROOT / 'dist124/cert.pem'), str(ROOT / 'dist124/key.pem'))
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    with (SESSION / 'capture.claim').open('x') as claim:
        claim.write(str(os.getpid()))
    (HERE / 'current_session.txt').write_text(str(SESSION) + '\n')
    (SESSION / 'server.pid').write_text(str(os.getpid()) + '\n')
    print('[644 capture] session=%s; listen=https://127.0.0.1:8644' % SESSION, flush=True)
    httpd.serve_forever()
