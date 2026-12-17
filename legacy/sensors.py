"""Read NVIDIA counters directly, with no subprocess per refresh."""
import atexit, ctypes as C, threading
from pathlib import Path

class Memory(C.Structure):
    _fields_=[(k,C.c_ulonglong) for k in ('total','free','used')]

class Nvidia:
    def __init__(self):
        self.lib=C.CDLL('libnvidia-ml.so.1')
        self.handle=C.c_void_p()
        if self.lib.nvmlInit_v2():raise OSError('NVML init')
        atexit.register(self.lib.nvmlShutdown)
        if self.lib.nvmlDeviceGetHandleByIndex_v2(0,C.byref(self.handle)):raise OSError('GPU index')
        name=C.create_string_buffer(128)
        self.lib.nvmlDeviceGetName(self.handle,name,len(name))
        self.name=name.value.decode(errors='replace')
    def sample(self):
        mem=Memory();temp=C.c_uint()
        self.lib.nvmlDeviceGetTemperature(self.handle,0,C.byref(temp))
        self.lib.nvmlDeviceGetMemoryInfo(self.handle,C.byref(mem))
        return [mem.used>>20,mem.total>>20,temp.value]

_lock=threading.Lock()
_gpu=None
def gpu():
    global _gpu
    with _lock:
        if _gpu is None:
            try:_gpu=Nvidia()
            except (OSError,AttributeError):_gpu=False
        return _gpu
def hardware():
    mem={}
    with Path('/proc/meminfo').open() as f:
        for line in f:
            k,v=line.split(':',1)
            if k in ('MemTotal','MemAvailable'):mem[k]=int(v.split()[0])>>10
            if len(mem)==2:break
    device=gpu()
    return [mem.get('MemAvailable',0),mem.get('MemTotal',0)]+(device.sample() if device else [0]*3)

def try_sample():
    try:
        row=hardware()
        return row if row[1]>0 else None
    except (OSError,ValueError,AttributeError,IndexError):
        return None
