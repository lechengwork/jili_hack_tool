"""One local replay server, 900-second hard limit, exact process-group cleanup."""
import datetime
import ctypes
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
RUN = HERE / 'replay/datecheck'
RUN.mkdir(parents=True, exist_ok=True)
stop = RUN / 'stop'
stop.unlink(missing_ok=True)
record = {'task': '573 offline SDK acceptance', 'started_at': datetime.datetime.now().astimezone().isoformat(),
          'cwd': str(HERE.parent.parent), 'timeout_seconds': 900, 'server_memory_bytes': 512 * 1024**2,
          'concurrency': 1, 'upstream': False, 'log': str(RUN / 'server.log')}

libproc = ctypes.CDLL('/usr/lib/libproc.dylib', use_errno=True)
def resident_bytes(pid):
    # Darwin proc_taskinfo begins with virtual_size and resident_size (uint64).
    buffer = ctypes.create_string_buffer(256)
    count = libproc.proc_pidinfo(pid, 4, 0, buffer, len(buffer))
    if count < 16:
        raise RuntimeError('Cannot monitor child memory; stopping acceptance')
    return ctypes.c_uint64.from_buffer(buffer, 8).value

def interrupted(signum, frame):
    raise KeyboardInterrupt

for sig in [signal.SIGTERM, signal.SIGINT, signal.SIGALRM]:
    signal.signal(sig, interrupted)
signal.alarm(900)
with (RUN / 'server.log').open('w') as log:
    proc = subprocess.Popen([sys.executable, '-B', '-u', str(HERE / 'replay_server.py')],
                            cwd=HERE.parent.parent, env=dict(os.environ, REPLAY_PORT='8574', REPLAY_SDK_COMPAT='1'),
                            stdout=log, stderr=log, start_new_session=True)
    record.update(pid=proc.pid, pgid=proc.pid)
    (RUN / 'receipt.json').write_text(json.dumps(record, indent=2) + '\n')
    print('573 bounded server started, pid=%d, hard timeout=900s' % proc.pid, flush=True)
    try:
        while proc.poll() is None and not stop.exists():
            rss = resident_bytes(proc.pid)
            record['peak_resident_bytes'] = max(rss, record.get('peak_resident_bytes', 0))
            if rss > record['server_memory_bytes']:
                raise RuntimeError('Server exceeded memory limit')
            time.sleep(.5)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)
        record.update(stopped_at=datetime.datetime.now().astimezone().isoformat(), exit_code=proc.returncode)
        try:
            os.killpg(proc.pid, 0)
            record['process_group_gone'] = False
        except ProcessLookupError:
            record['process_group_gone'] = True
        (RUN / 'receipt.json').write_text(json.dumps(record, indent=2) + '\n')
        print('573 cleanup: ' + json.dumps(record), flush=True)
