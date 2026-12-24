"""Capture everything the PC plays EXCEPT Voice Beat itself (Windows 10 2004+ process loopback).

A normal device loopback also hears our own headphone output (soundboard preview, "hear myself"),
which would put your voice in recordings twice, or in ones that are meant to leave it out.
"""
import ctypes
import os
import threading
from ctypes import POINTER, Structure, byref, c_int, c_longlong, c_ubyte, c_uint32, c_uint64, c_ulong, c_ushort, c_void_p

import numpy as np

SR = 48000

try:
    import comtypes
    from comtypes import COMMETHOD, COMObject, GUID, HRESULT, IUnknown

    class _IAgileObject(IUnknown):
        _iid_ = GUID("{94EA2B94-E9CC-49E0-C0FF-EE64CA8F5B90}")
        _methods_ = []

    class _IAsyncOp(IUnknown):
        _iid_ = GUID("{72A22D78-CDE4-431D-B8CC-843A71199B6D}")
        _methods_ = [COMMETHOD([], HRESULT, "GetActivateResult",
                               (["in"], POINTER(ctypes.c_long), "hr"),
                               (["in"], POINTER(POINTER(IUnknown)), "obj"))]

    class _IHandler(IUnknown):
        _iid_ = GUID("{41D949AB-9862-444A-80F6-C261334DA5EB}")
        _methods_ = [COMMETHOD([], HRESULT, "ActivateCompleted", (["in"], POINTER(_IAsyncOp), "op"))]

    class _WaveFormat(Structure):
        _pack_ = 1
        _layout_ = "ms"
        _fields_ = [("tag", c_ushort), ("channels", c_ushort), ("rate", c_uint32), ("bytes_per_sec", c_uint32),
                    ("align", c_ushort), ("bits", c_ushort), ("extra", c_ushort)]

    class _IAudioClient(IUnknown):
        _iid_ = GUID("{1CB9AD4C-DBFA-4C32-B178-C2F568A703B2}")
        _methods_ = [
            COMMETHOD([], HRESULT, "Initialize", (["in"], c_int), (["in"], c_uint32), (["in"], c_longlong),
                      (["in"], c_longlong), (["in"], POINTER(_WaveFormat)), (["in"], c_void_p)),
            COMMETHOD([], HRESULT, "GetBufferSize", (["in"], POINTER(c_uint32))),
            COMMETHOD([], HRESULT, "GetStreamLatency", (["in"], POINTER(c_longlong))),
            COMMETHOD([], HRESULT, "GetCurrentPadding", (["in"], POINTER(c_uint32))),
            COMMETHOD([], HRESULT, "IsFormatSupported", (["in"], c_int), (["in"], c_void_p), (["in"], c_void_p)),
            COMMETHOD([], HRESULT, "GetMixFormat", (["in"], c_void_p)),
            COMMETHOD([], HRESULT, "GetDevicePeriod", (["in"], c_void_p), (["in"], c_void_p)),
            COMMETHOD([], HRESULT, "Start"),
            COMMETHOD([], HRESULT, "Stop"),
            COMMETHOD([], HRESULT, "Reset"),
            COMMETHOD([], HRESULT, "SetEventHandle", (["in"], c_void_p)),
            COMMETHOD([], HRESULT, "GetService", (["in"], POINTER(GUID)), (["in"], POINTER(c_void_p))),
        ]

    class _ICapture(IUnknown):
        _iid_ = GUID("{C8ADBD64-E71E-48A0-A4DE-185C395CD317}")
        _methods_ = [
            COMMETHOD([], HRESULT, "GetBuffer", (["in"], POINTER(c_void_p)), (["in"], POINTER(c_uint32)),
                      (["in"], POINTER(c_uint32)), (["in"], POINTER(c_uint64)), (["in"], POINTER(c_uint64))),
            COMMETHOD([], HRESULT, "ReleaseBuffer", (["in"], c_uint32)),
            COMMETHOD([], HRESULT, "GetNextPacketSize", (["in"], POINTER(c_uint32))),
        ]

    class _Handler(COMObject):
        # IAgileObject: Windows calls back from its own worker thread
        _com_interfaces_ = [_IHandler, _IAgileObject]

        def __init__(self):
            super().__init__()
            self.done = threading.Event()

        def ActivateCompleted(self, this, op):
            self.done.set()
            return 0
except Exception:  # pragma: no cover - not on Windows / comtypes missing
    comtypes = None


class _Params(Structure):
    _fields_ = [("type", c_int), ("pid", c_uint32), ("mode", c_int)]


class _PropVariant(Structure):
    _fields_ = [("vt", c_ushort), ("r1", c_ushort), ("r2", c_ushort), ("r3", c_ushort),
                ("size", c_ulong), ("data", POINTER(c_ubyte))]


class ProcessLoopback:
    """Background thread that pushes (n, 2) float32 blocks at 48 kHz into `sink`."""

    def __init__(self, sink):
        self._sink = sink
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._thread = None
        self.error: str | None = None

    def start(self, timeout: float = 3.0) -> bool:
        """True once capture is running; False (see .error) if this Windows can't do it."""
        if comtypes is None:
            self.error = "comtypes missing"
            return False
        self._thread = threading.Thread(target=self._run, name="pc-audio", daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout):
            self.error = self.error or "timeout"
            self._stop.set()
        return self.error is None

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None

    def _activate(self):
        params = _Params(1, os.getpid(), 1)      # process loopback, exclude our process tree
        prop = _PropVariant(vt=65, size=ctypes.sizeof(params),
                            data=ctypes.cast(ctypes.pointer(params), POINTER(c_ubyte)))
        handler = _Handler()
        op = POINTER(_IAsyncOp)()
        fn = ctypes.WinDLL("Mmdevapi").ActivateAudioInterfaceAsync
        fn.argtypes = [ctypes.c_wchar_p, POINTER(GUID), c_void_p, POINTER(_IHandler), POINTER(POINTER(_IAsyncOp))]
        fn.restype = HRESULT
        fn("VAD\\Process_Loopback", byref(_IAudioClient._iid_), byref(prop),
           handler.QueryInterface(_IHandler), byref(op))
        if not handler.done.wait(2.5):
            raise TimeoutError("activation timed out")
        hr, unk = ctypes.c_long(), POINTER(IUnknown)()
        op.GetActivateResult(byref(hr), byref(unk))
        if hr.value < 0:
            raise OSError(f"activation failed: 0x{hr.value & 0xffffffff:08x}")
        return unk.QueryInterface(_IAudioClient)

    def _run(self):
        k32 = ctypes.WinDLL("kernel32")
        k32.CreateEventW.restype = c_void_p
        k32.WaitForSingleObject.argtypes = [c_void_p, c_uint32]
        k32.CloseHandle.argtypes = [c_void_p]
        event = client = cap = None
        comtypes.CoInitializeEx(0)               # this thread joins the MTA
        try:
            client = self._activate()
            fmt = _WaveFormat(3, 2, SR, SR * 8, 8, 32, 0)     # float32 stereo
            # shared mode; loopback | event callback | auto convert | default-quality SRC
            client.Initialize(0, 0x00020000 | 0x00040000 | 0x80000000 | 0x08000000, 2_000_000, 0, byref(fmt), None)
            event = k32.CreateEventW(None, False, False, None)
            client.SetEventHandle(event)
            p = c_void_p()
            client.GetService(byref(_ICapture._iid_), byref(p))
            cap = ctypes.cast(p, POINTER(_ICapture))
            client.Start()
            self._ready.set()
            n, data, flags = c_uint32(), c_void_p(), c_uint32()
            while not self._stop.is_set():
                k32.WaitForSingleObject(event, 100)
                while True:
                    cap.GetNextPacketSize(byref(n))
                    if not n.value:
                        break
                    cap.GetBuffer(byref(data), byref(n), byref(flags), None, None)
                    if flags.value & 2 or not data.value:      # AUDCLNT_BUFFERFLAGS_SILENT
                        block = np.zeros((n.value, 2), np.float32)
                    else:
                        raw = ctypes.string_at(data.value, n.value * 8)
                        block = np.frombuffer(raw, np.float32).reshape(-1, 2)
                    cap.ReleaseBuffer(n.value)
                    self._sink(block)
            client.Stop()
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
        finally:
            self._ready.set()
            cap = client = None                  # release COM objects before leaving the apartment
            if event:
                k32.CloseHandle(event)
            comtypes.CoUninitialize()
