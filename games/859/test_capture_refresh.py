"""Regression: current source discovery and fail-closed codec binding."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import capture_codec
import refresh_capture_assets as refresh
from capture_codec import configure_codec, persist_capture_key

HERE = Path(__file__).resolve().parent
ORIGIN = 'https://uat-wbgame.jlfafafa3.com'


class Response:
    def __init__(self, path, body):
        self.url = ORIGIN + '/' + path
        self.body = body
        self.headers = {'Content-Type': 'application/octet-stream'}
    def raise_for_status(self):
        pass
    def iter_content(self, size):
        yield self.body
    def close(self):
        pass


class RefreshTests(unittest.TestCase):
    def setUp(self):
        (HERE / 'webcap').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=HERE / 'webcap')
        self.session = Path(self.temp.name)
        self.launch = {'capture_session': str(self.session)}
        self.bodies = {
            'fg5jp/': b'<html><script src="src/import-map.new.json"></script><script>System.import(\'./index.new.js\')</script></html>',
            'fg5jp/index.new.js': b'System.register(["./application.new.js"],function(){});',
            'fg5jp/application.new.js': b"settingsPath: 'src/settings.new.json'",
            'fg5jp/src/settings.new.json': json.dumps({'CocosEngine':'3.8.8','assets':{'bundleVers':{'main':'aa5fe','game':'f1ac7'}}}).encode(),
            'fg5jp/src/import-map.new.json': b'{"imports":{"cc":"./../cocos-js/cc.new.js"}}',
            'fg5jp/assets/main/config.aa5fe.json': b'{"name":"main"}',
            'fg5jp/assets/main/index.aa5fe.js': b'original-current-code',
            'fg5jp/assets/game/config.f1ac7.json': b'{"name":"game"}',
            'fg5jp/assets/game/index.f1ac7.js': b'original-game-code',
            'fg5jp/cocos-js/cc.new.js': b'original-current-engine',
        }
    def tearDown(self):
        self.temp.cleanup()
    def run_refresh(self, redirect=False):
        def get(url, **kwargs):
            path = url.removeprefix(ORIGIN + '/')
            response = Response(path, self.bodies[path])
            if redirect:
                response.url = 'https://another-origin.invalid/' + path
            return response
        profile = {'origin': ORIGIN, 'document_host':'uat-wbgame.jlfafafa3.com'}
        with patch.object(refresh,'launch_profile',return_value=profile), patch.object(refresh.requests.Session,'get',side_effect=get):
            return refresh.refresh(self.launch)
    def test_discovers_new_build_without_archived_cache(self):
        report = self.run_refresh()
        self.assertEqual(report['main_version'],'aa5fe')
        self.assertEqual(report['reused_public_files'],0)
        self.assertEqual(len(report['files']),10)
        self.assertFalse((self.session/'static/fg5jp/assets/main/index.60c60.js').exists())
    def test_rejects_cross_origin_redirect(self):
        with self.assertRaisesRegex(ValueError,'origin'):
            self.run_refresh(redirect=True)
        self.assertFalse((self.session/'frontend_refresh.json').exists())
    def test_rejects_traversal_from_current_entry(self):
        self.bodies['fg5jp/'] = b"System.import('./../../outside.js')"
        with self.assertRaisesRegex(ValueError,'path'):
            self.run_refresh()
    def test_unknown_codec_is_blocked(self):
        self.run_refresh()
        with self.assertRaisesRegex(ValueError,'unverified'):
            configure_codec(self.session)
    def test_changed_bytes_after_refresh_are_blocked(self):
        self.run_refresh()
        carrier='fg5jp/assets/main/index.aa5fe.js'
        proof={'ok':True,'carrier_relative':carrier,'carrier_sha256':hashlib.sha256(b'original-current-code').hexdigest()}
        (self.session/'analysis/current').mkdir(parents=True)
        (self.session/'analysis/current/codec_schema_validation.json').write_text(json.dumps(proof))
        (self.session/'webcap').mkdir()
        inner=self.session/'webcap/s';inner.mkdir()
        (self.session/'static').rename(inner/'static')
        (self.session/'frontend_refresh.json').rename(inner/'frontend_refresh.json')
        (inner/'static'/carrier).write_bytes(b'changed')
        with patch.object(capture_codec,'HERE',self.session):
            with self.assertRaisesRegex(ValueError,'changed after refresh'):
                configure_codec(inner)
    def test_key_sidecar_is_private_atomic_and_idempotent(self):
        key=bytes(range(32))
        persist_capture_key(self.session,key)
        persist_capture_key(self.session,key)
        path=self.session/'key.json'
        self.assertEqual(path.stat().st_mode & 0o777,0o600)
        self.assertEqual(bytes.fromhex(json.loads(path.read_text())['key']),key)
        self.assertEqual(list(self.session.glob('.key.*')),[])
    def test_conflicting_key_is_preserved(self):
        persist_capture_key(self.session,bytes(32))
        before=(self.session/'key.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'preserved'):
            persist_capture_key(self.session,bytes([1])*32)
        self.assertEqual((self.session/'key.json').read_bytes(),before)


if __name__ == '__main__':
    unittest.main()
