"""Minimal read-only mono FLAC adapter via system libsndfile for Linux host tests."""
import ctypes as c
import numpy as np
class Info(c.Structure):
    _fields_=[('frames',c.c_int64)]+[(n,c.c_int) for n in ('rate','channels','format','sections','seekable')]
lib=c.CDLL("libsndfile.so.1")
lib.sf_open.argtypes=[c.c_char_p,c.c_int,c.POINTER(Info)]
lib.sf_open.restype=c.c_void_p
lib.sf_readf_double.argtypes=[c.c_void_p,c.c_void_p,c.c_int64]
lib.sf_readf_double.restype=c.c_int64
lib.sf_close.argtypes=[c.c_void_p]
def read(path,dtype='float64',always_2d=False):
    i=Info()
    f=lib.sf_open(str(path).encode(),16,c.byref(i))
    if not f: raise OSError(str(path))
    try:
        assert i.channels==1
        x=np.empty(i.frames)
        assert lib.sf_readf_double(f,x.ctypes.data,i.frames)==i.frames
        return (x[:,None] if always_2d else x).astype(dtype,copy=False),i.rate
    finally: lib.sf_close(f)
lib.sf_version_string.restype = c.c_char_p
__version__ = 'ctypes-' + lib.sf_version_string().decode('ascii')
