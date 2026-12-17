"""Validate the original transport ABI and fail-closed local public-key adapter."""
import json,subprocess,tempfile,unittest
from pathlib import Path
from crypto_compat import patch
HERE=Path(__file__).resolve().parent
class CryptoCompatibility(unittest.TestCase):
 def test_original_wasm_abi_preserved(self):
  original=(HERE/'analysis/replay-refresh-21c8e/transport-original.wasm').read_bytes();patched,proof=patch(original)
  self.assertTrue(proof['signature_verification_preserved']);self.assertEqual(len(patched),len(original));self.assertEqual(proof['changed_bytes'],63)
  with tempfile.TemporaryDirectory()as directory:
   p=Path(directory)/'patched.wasm';p.write_bytes(patched)
   code="const fs=require('fs'),assert=require('assert');const a=fs.readFileSync(process.argv[1]),b=fs.readFileSync(process.argv[2]);assert(WebAssembly.validate(b));const x=new WebAssembly.Module(a),y=new WebAssembly.Module(b);assert.deepStrictEqual(WebAssembly.Module.imports(x),WebAssembly.Module.imports(y));assert.deepStrictEqual(WebAssembly.Module.exports(x),WebAssembly.Module.exports(y));"
   subprocess.run(['node','--max-old-space-size=64','-e',code,str(HERE/'analysis/replay-refresh-21c8e/transport-original.wasm'),str(p)],check=True,timeout=10,capture_output=True)
 def test_unknown_and_already_patched_module_rejected(self):
  original=(HERE/'analysis/replay-refresh-21c8e/transport-original.wasm').read_bytes();changed=bytearray(original);changed[200]^=1
  for data in [b'',bytes(changed),patch(original)[0]]:
   with self.assertRaises(ValueError):patch(data)
if __name__=='__main__':unittest.main()
