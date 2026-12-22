"""Small offline reader for the single-channel PCM recordings, via libsndfile."""
import ctypes as c
from ctypes.util import find_library
import numpy as np
class Info(c.Structure):
    _fields_=[('frames',c.c_int64)]+[(k,c.c_int) for k in ('samplerate','channels','format','sections','seekable')]
def read(path):
    lib=c.CDLL(find_library('sndfile'))
    lib.sf_open.argtypes=[c.c_char_p,c.c_int,c.POINTER(Info)]
    lib.sf_open.restype=c.c_void_p
    lib.sf_readf_double.argtypes=[c.c_void_p,c.c_void_p,c.c_int64]
    lib.sf_readf_double.restype=c.c_int64
    lib.sf_close.argtypes=[c.c_void_p]
    info=Info()
    f=lib.sf_open(str(path).encode(),0x10,c.byref(info))
    if not f:raise IOError(path)
    try:
        assert info.channels==1
        data=np.empty(info.frames,dtype=np.float64)
        assert lib.sf_readf_double(f,data.ctypes.data,info.frames)==info.frames
        return data,info.samplerate
    finally:lib.sf_close(f)
