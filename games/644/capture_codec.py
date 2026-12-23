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
    session = Path(session).resolve()
    if session.parent != HERE / 'webcap':
        raise ValueError('Unexpected capture session')
    manifest = json.loads((session / 'frontend_refresh.json').read_text())
    carriers = [p for p in manifest['files'] if p.startswith('gme/assets/main/index.') and p.endswith('.js')]
    if len(carriers) != 1:
        raise ValueError('Current codec carrier unresolved')
    carrier = carriers[0]
    digest = hashlib.sha256((session / 'static' / carrier).read_bytes()).hexdigest()
    if digest != manifest['files'][carrier]['sha256']:
        raise ValueError('Current source changed after refresh')
    # analysis/current stays bound to the 21c8e build used by replay.
    for analysis in [HERE / 'analysis/4dcb5', HERE / 'analysis/current', HERE / 'analysis']:
        proof = json.loads((analysis / 'codec_schema_validation.json').read_text())
        if not proof.get('ok') or digest != proof['carrier_sha256']:
            continue
        requirements = json.loads((analysis / 'codec_probe_requirements.json').read_text())
        if requirements['sha256'] != digest or requirements['source_relative'] != carrier:
            raise ValueError('Codec source evidence mismatch')
        for name, key in [('customProto.factory.js', 'factory_sha256'),
                          ('outer_constants.json', 'outer_constants_sha256')]:
            if hashlib.sha256((analysis / name).read_bytes()).hexdigest() != requirements[key]:
                raise ValueError('Codec artifact changed: ' + name)
        if hashlib.sha256((HERE / 'protocol_schema.json').read_bytes()).hexdigest() != proof['schema_sha256']:
            raise ValueError('Verified game schema changed')
        import math_adapter
        math_adapter.ORIGINAL_CODEC_CHECK = analysis / 'check_payload.cjs'
        return proof
    raise ValueError('Current 644 codec is unverified; retain source and verify before capturing math')
