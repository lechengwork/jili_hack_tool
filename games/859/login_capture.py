"""Fresh THB capture preparation; own verified fg5jpProto adapter."""
from pathlib import Path
import sys,signal,ctypes,threading,os,time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'routex'))
from new_game_capture_support import prepare
if __name__=='__main__':
    signal.alarm(150)
    lib=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True)
    def monitor():
        while True:
            buf=ctypes.create_string_buffer(256);n=lib.proc_pidinfo(os.getpid(),4,0,buf,len(buf))
            if n<16 or ctypes.c_uint64.from_buffer(buf,8).value>512*1024**2:os._exit(137)
            time.sleep(.25)
    threading.Thread(target=monitor,daemon=True).start()
    prepare(859,require_codec=True)
