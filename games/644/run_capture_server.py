"""Bounded local capture service. Fresh prepared session; no browser auto-launch."""
import ctypes
import datetime
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
launch = json.loads((HERE / 'login_session.local.json').read_text())
session = Path(launch['capture_session'])
stop_file = session / 'stop'
record = {'task': '644 THB new-session capture with immediate math', 'started_at': datetime.datetime.now().astimezone().isoformat(),
          'cwd': str(HERE.parent.parent), 'session': str(session), 'timeout_seconds': 900,
          'server_memory_limit': 512 * 1024**2, 'concurrency': 1, 'log': str(session / 'server.log')}
libproc = ctypes.CDLL('/usr/lib/libproc.dylib', use_errno=True)

def interrupt(signum, frame):
    raise KeyboardInterrupt

for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGALRM):
    signal.signal(signum, interrupt)
signal.alarm(900)

with (session / 'server.log').open('w') as log:
    proc = subprocess.Popen([sys.executable, '-B', '-u', str(HERE / 'capture_server.py'), '--session', str(session)],
                            cwd=HERE.parent.parent, stdout=log, stderr=log, start_new_session=True)
    record.update(pid=proc.pid, pgid=proc.pid)
    (session / 'run_receipt.json').write_text(json.dumps(record, indent=2) + '\n')
    print('644 capture started pid=%d; timeout=900s; session=%s' % (proc.pid, session), flush=True)
    try:
        while proc.poll() is None and not stop_file.exists():
            memory = ctypes.create_string_buffer(256)
            n = libproc.proc_pidinfo(proc.pid, 4, 0, memory, len(memory))
            if n < 16:
                raise RuntimeError('Cannot monitor capture memory')
            rss = ctypes.c_uint64.from_buffer(memory, 8).value
            record['peak_resident_bytes'] = max(record.get('peak_resident_bytes', 0), rss)
            if rss > record['server_memory_limit']:
                raise RuntimeError('Capture memory limit exceeded')
            time.sleep(.5)
    except KeyboardInterrupt:
        pass
    finally:
        browser_pid = session / 'chrome.pid'
        if browser_pid.exists():
            pid = int(browser_pid.read_text())
            check = subprocess.run(['/bin/ps', '-p', str(pid), '-o', 'command='], capture_output=True, text=True)
            if check.returncode == 0 and '--user-data-dir=' + str(session / 'chrome-profile') in check.stdout:
                try:os.killpg(pid, signal.SIGTERM)
                except ProcessLookupError:pass
        try:os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:pass
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL);proc.wait(timeout=5)
        record.update(stopped_at=datetime.datetime.now().astimezone().isoformat(), exit_code=proc.returncode)
        usage=subprocess.check_output(['/bin/ps','-axo','pgid=,stat='],text=True)
        record['server_group_gone']=not any(len(row.split())==2 and int(row.split()[0])==proc.pid and 'Z' not in row.split()[1] for row in usage.splitlines())
        (session / 'run_receipt.json').write_text(json.dumps(record, indent=2) + '\n')
        print('644 capture cleaned up; exit=%s' % proc.returncode, flush=True)
