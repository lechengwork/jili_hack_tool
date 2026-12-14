"""Regression: current source discovery and fail-closed codec binding."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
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
            'gme/': b'<html><script src="src/import-map.new.json"></script><script>System.import(\'./index.new.js\')</script></html>',
            'gme/index.new.js': b'System.register(["./application.new.js"],function(){});',
            'gme/application.new.js': b"settingsPath: 'src/settings.new.json'",
            'gme/src/settings.new.json': json.dumps({'CocosEngine':'3.8.8','assets':{'bundleVers':{'main':'21c8e'}}}).encode(),
            'gme/src/import-map.new.json': b'{"imports":{"cc":"./../cocos-js/cc.new.js"}}',
            'gme/assets/main/config.21c8e.json': b'{"name":"main"}',
            'gme/assets/main/index.21c8e.js': b'original-current-code',
            'gme/cocos-js/cc.new.js': b'original-current-engine',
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
        self.assertEqual(report['main_version'],'21c8e')
        self.assertEqual(report['reused_public_files'],0)
        self.assertEqual(len(report['files']),8)
        self.assertFalse((self.session/'static/gme/assets/main/index.13619.js').exists())
    def test_rejects_cross_origin_redirect(self):
        with self.assertRaisesRegex(ValueError,'origin'):
            self.run_refresh(redirect=True)
        self.assertFalse((self.session/'frontend_refresh.json').exists())
    def test_rejects_traversal_from_current_entry(self):
        self.bodies['gme/'] = b"System.import('./../../outside.js')"
        with self.assertRaisesRegex(ValueError,'path'):
            self.run_refresh()
    def test_unknown_codec_is_blocked(self):
        self.run_refresh()
        with self.assertRaisesRegex(ValueError,'unverified'):
            configure_codec(self.session)
    def test_changed_bytes_after_refresh_are_blocked(self):
        self.run_refresh()
        (self.session/'static/gme/assets/main/index.21c8e.js').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'changed after refresh'):
            configure_codec(self.session)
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
