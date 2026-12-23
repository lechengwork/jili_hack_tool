"""Bind live math to an independently verified original source build."""
import hashlib
import json
import os
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def persist_capture_key(session, key):
    """Publish a private key sidecar atomically; never replace another key."""
    session=Path(session)
    target=session/'key.json'
    if target.exists():
        if bytes.fromhex(json.loads(target.read_text())['key']) != key:
            raise ValueError('Existing session key differs; preserved')
        return
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',dir=session,prefix='.key.',delete=False) as output:
            temporary=Path(output.name)
            json.dump({'key':key.hex(),'source':'own-session GRV/client public key'},output)
            output.flush();os.fsync(output.fileno())
        os.link(temporary,target)
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)


def configure_codec(session):
    """Select the verified codec whose original source is the one this session loaded."""
    session = Path(session).resolve()
    if session.parent != HERE / 'webcap':
        raise ValueError('Unexpected capture session')
    manifest = json.loads((session / 'frontend_refresh.json').read_text())
    for analysis in [HERE / 'analysis/current', HERE / 'analysis']:
        proof_file = analysis / 'codec_schema_validation.json'
        if not proof_file.is_file():
            continue
        proof = json.loads(proof_file.read_text())
        # The archived December 3 proof predates carrier_relative.
        carrier = proof.get('carrier_relative', 'fullhouse9/assets/game/index.074e9.js')
        if not proof.get('ok') or carrier not in manifest['files']:
            continue
        digest = hashlib.sha256((session / 'static' / carrier).read_bytes()).hexdigest()
        if digest != manifest['files'][carrier]['sha256']:
            raise ValueError('Current source changed after refresh')
        if digest != proof['carrier_sha256']:
            continue
        artifacts = [(analysis / 'customProto.factory.js', proof['factory_sha256']),
                     (HERE / 'protocol_schema.json', proof['schema_sha256'])]
        if 'outer_constants_sha256' in proof:
            artifacts.append((analysis / 'outer_constants.json', proof['outer_constants_sha256']))
        for path, expected in artifacts:
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError('Verified codec artifact changed: ' + path.name)
        import math_adapter
        math_adapter.ORIGINAL_CODEC_CHECK = analysis / 'check_payload.cjs'
        return proof
    raise ValueError('Current 588 codec is unverified; retain source and verify before capturing math')
