"""Write verified game-specific SPIN results immediately, without a finish step."""
import json
import os
from pathlib import Path
import tempfile
import hashlib


def _write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if json.loads(path.read_text(encoding='utf-8')) == value:
            return
        raise FileExistsError('Existing math JSON differs; preserved: ' + str(path))
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.' + path.name + '.', delete=False) as f:
            temporary = Path(f.name)
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        # Publish the fully flushed inode atomically, without replacing a file
        # created by an editor or another exporter since the existence check.
        # Both paths are on the same filesystem. Unsupported hard links fail
        # closed; never fall back to a replacing rename or a partial copy.
        os.link(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def export_spin(decoded, game_dir, session, decode, encode, provenance=None, input_math=None):
    """Return None for non-SPIN/error/unverified replies, else an ok/error report.

    Unknown schemas stay in the raw capture and math_errors.jsonl; they must not
    become plausible-looking math JSON. Existing edited math is never overwritten.
    Call under the collector lock (or after capture stops during finish).
    """
    if decoded.get('type') != 0 or decoded.get('ret') != 0 or decoded.get('_sig_ok') is not True:
        return None
    game_dir, session = Path(game_dir), Path(session)
    payload = bytes(decoded['raw'])
    try:
        result = decode(payload)
        rid = result['roundIndexV2']
        if not rid.isdigit() or not rid.endswith(game_dir.name):
            raise ValueError('Round ID does not match game directory')
        if encode(result) != payload:
            raise ValueError('Math codec did not preserve the complete SPIN payload')
        _write_json(session / 'math' / (rid + '.json'), result)
        if input_math is not None:
            _write_json(session / 'request_math' / (rid + '.json'), input_math)
        target = game_dir / 'math' / (rid + '.json')
        _write_json(target, result)
        if input_math is not None:
            _write_json(game_dir / 'request_math' / (rid + '.json'), input_math)
        if provenance is not None:
            _write_json(game_dir / 'math_provenance' / (rid + '.json'), {
                **provenance, 'provider_game_id': int(game_dir.name), 'round_id': rid,
                'payload_sha256': hashlib.sha256(payload).hexdigest(),
                'signature_verified': True, 'complete_payload_roundtrip': True})
        return {'ok': True, 'round_id': rid, 'path': str(target)}
    except Exception as error:
        report = {'ok': False, 'idx': decoded.get('idx'),
                  'error': type(error).__name__ + ': ' + str(error),
                  'payload_hex': payload.hex()}
        session.mkdir(parents=True, exist_ok=True)
        log = 'math_conflicts.jsonl' if isinstance(error, FileExistsError) else 'math_errors.jsonl'
        with (session / log).open('a', encoding='utf-8') as f:
            f.write(json.dumps(report, ensure_ascii=False) + '\n')
        return report


def format_status(report):
    if report is None:
        return ''
    if report['ok']:
        return ' math=OK file=' + report['path']
    return ' math=ERROR ' + report['error'] + ' (raw retained; see session/math_errors.jsonl or math_conflicts.jsonl)'
