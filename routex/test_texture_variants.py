"""Regression checks for mixed Cocos revisions and orphan texture validation."""
import json,tempfile,unittest
from pathlib import Path
import texture_variants as textures

class TextureMetadataTests(unittest.TestCase):
 def test_pack_revision_follows_config_not_first_glob_result(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);bundle=root/'assets/cn';(bundle/'import/ab').mkdir(parents=True)
   (bundle.parent/'versions.json').write_text(json.dumps({'cn':'new'}))
   for revision,width,typed in [('old',10,False),('new',20,True)]:
    config={'name':'cn','uuids':['aa001122','abpack'],'versions':{'native':[0,revision+'tex'],'import':[1,revision+'pack']},'packs':{'abpack':['0']}}
    (bundle/('config.'+revision+'.json')).write_text(json.dumps(config))
    record={'fmt':'0_4_7@93','w':width,'h':width+1}
    pack={'type':'cc.ImageAsset','data':[[record]]}if typed else[1,0,0,[],0,[[record]]]
    (bundle/'import/ab'/('abpack.'+revision+'pack.json')).write_text(json.dumps(pack))
   targets,missing,binary=textures.declared_webps(root)
   by_name={p.name:r for p,r in targets.items()}
   self.assertFalse(missing);self.assertFalse(binary)
   self.assertEqual(by_name['aa001122.newtex.webp']['width'],20)
   self.assertTrue(by_name['aa001122.newtex.webp']['manifest_selected'])
   self.assertEqual(by_name['aa001122.oldtex.webp']['width'],10)
   self.assertIs(by_name['aa001122.oldtex.webp']['manifest_selected'],False)
   report=textures.audit(root)
   self.assertFalse(report['passed']);self.assertFalse(report['active_passed'])
   self.assertEqual(report['active_required_webp'],1)
   self.assertEqual(len(report['historical_asset_errors']),1)

 def test_existing_webp_without_metadata_is_not_silently_skipped(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);(root/'orphan.webp').write_bytes(b'not an image')
   report=textures.audit(root)
   self.assertEqual(report['required_webp'],1)
   self.assertFalse(report['passed'])
   self.assertIn('Invalid WebP',report['assets'][0]['error'])

class PngFallbackTests(unittest.TestCase):
 def fixture(self, root, fmt='7@96_6@72_0_5@85'):
  import base64
  bundle=root/'assets/common';(bundle/'import/ab').mkdir(parents=True);(bundle/'native/aa').mkdir(parents=True)
  config={'name':'common','uuids':['aaTexture','abpack'],'versions':{'native':[0,'rev'],'import':[1,'packrev']},'packs':{'abpack':[0]}}
  (bundle/'config.current.json').write_text(json.dumps(config))
  (bundle/'import/ab/abpack.packrev.json').write_text(json.dumps([1,0,0,[],0,[[{'fmt':fmt,'w':1,'h':1}]]]))
  stem=bundle/'native/aa/aaTexture.rev';stem.with_suffix('.rev.astc').write_bytes(bytes.fromhex('13aba15c04040101000001000001000000')+bytes(16))
  png=stem.with_suffix('.rev.png');png.write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII='));return png
 def test_declared_png_fallback_is_checked_without_inventing_webp(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);png=self.fixture(root);r=textures.audit(root)
   self.assertTrue(r['passed']);self.assertEqual(r['required_webp'],0);self.assertEqual(len(r['non_webp_fallbacks']),1)
   self.assertEqual(r['non_webp_fallbacks'][0]['status'],'ok');self.assertFalse(png.with_suffix('.webp').exists())
 def test_historical_png_does_not_count_as_active_coverage(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);self.fixture(root);(root/'assets/versions.json').write_text(json.dumps({'common':'other'}));r=textures.audit(root)
   self.assertTrue(r['passed']);self.assertFalse(r['active_passed'])
 def test_invalid_or_missing_png_does_not_pass(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);png=self.fixture(root);png.write_bytes(b'not png');self.assertFalse(textures.audit(root)['passed'])
   png.unlink();self.assertFalse(textures.audit(root)['passed'])
 def test_declared_webp_cannot_be_replaced_by_png(self):
  with tempfile.TemporaryDirectory()as td:
   root=Path(td);self.fixture(root,'7_4_0');r=textures.audit(root)
   self.assertFalse(r['passed']);self.assertEqual(r['required_webp'],1);self.assertEqual(r['non_webp_fallbacks'],[])

if __name__=='__main__':unittest.main()
