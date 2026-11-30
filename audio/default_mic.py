"""Read / change the Windows default recording device (like "Set Voicemod as default mic").

Uses the Core Audio device enumerator plus the undocumented-but-stable IPolicyConfig
interface that the Windows Sound control panel itself uses.
"""
import subprocess
from ctypes import POINTER, Structure, c_ushort, c_void_p, c_wchar_p
from ctypes.wintypes import DWORD, UINT

try:
    import comtypes
    from comtypes import COMMETHOD, GUID, HRESULT, IUnknown
    _OK = True
except ImportError:  # pragma: no cover
    _OK = False

E_CAPTURE = 1
DEVICE_STATE_ACTIVE = 1
ROLES = (0, 1, 2)  # console, multimedia, communications

if _OK:
    class PROPERTYKEY(Structure):
        _fields_ = [("fmtid", GUID), ("pid", DWORD)]

    class PROPVARIANT(Structure):
        _fields_ = [("vt", c_ushort), ("r1", c_ushort), ("r2", c_ushort), ("r3", c_ushort),
                    ("pwszVal", c_wchar_p), ("pad", c_void_p)]

    PKEY_FRIENDLY_NAME = PROPERTYKEY(GUID("{a45c254e-df1c-4efd-8020-67d146a850e0}"), 14)

    class IPropertyStore(IUnknown):
        _iid_ = GUID("{886d8eeb-8cf2-4446-8d02-cdba1dbdcf99}")
        _methods_ = [
            COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(DWORD), "count")),
            COMMETHOD([], HRESULT, "GetAt", (["in"], DWORD, "i"), (["out"], POINTER(PROPERTYKEY), "key")),
            COMMETHOD([], HRESULT, "GetValue", (["in"], POINTER(PROPERTYKEY), "key"),
                      (["out"], POINTER(PROPVARIANT), "value")),
        ]

    class IMMDevice(IUnknown):
        _iid_ = GUID("{D666063F-1587-4E43-81F1-B948E807363F}")
        _methods_ = [
            COMMETHOD([], HRESULT, "Activate", (["in"], POINTER(GUID), "iid"), (["in"], DWORD, "ctx"),
                      (["in"], c_void_p, "params"), (["out"], POINTER(c_void_p), "iface")),
            COMMETHOD([], HRESULT, "OpenPropertyStore", (["in"], DWORD, "stgm"),
                      (["out"], POINTER(POINTER(IPropertyStore)), "store")),
            COMMETHOD([], HRESULT, "GetId", (["out"], POINTER(c_wchar_p), "id")),
            COMMETHOD([], HRESULT, "GetState", (["out"], POINTER(DWORD), "state")),
        ]

    class IMMDeviceCollection(IUnknown):
        _iid_ = GUID("{0BD7A1BE-7A1A-44DB-8397-CC5392387B5E}")
        _methods_ = [
            COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(UINT), "count")),
            COMMETHOD([], HRESULT, "Item", (["in"], UINT, "i"), (["out"], POINTER(POINTER(IMMDevice)), "dev")),
        ]

    class IMMDeviceEnumerator(IUnknown):
        _iid_ = GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
        _methods_ = [
            COMMETHOD([], HRESULT, "EnumAudioEndpoints", (["in"], DWORD, "flow"), (["in"], DWORD, "mask"),
                      (["out"], POINTER(POINTER(IMMDeviceCollection)), "devices")),
            COMMETHOD([], HRESULT, "GetDefaultAudioEndpoint", (["in"], DWORD, "flow"), (["in"], DWORD, "role"),
                      (["out"], POINTER(POINTER(IMMDevice)), "dev")),
        ]

    class IPolicyConfig(IUnknown):
        _iid_ = GUID("{f8679f50-850a-41cf-9c72-430f290290c8}")
        # first ten slots are never called; only their count matters for the vtable
        _methods_ = [COMMETHOD([], HRESULT, f"_unused{i}") for i in range(10)] + [
            COMMETHOD([], HRESULT, "SetDefaultEndpoint", (["in"], c_wchar_p, "device_id"), (["in"], DWORD, "role")),
        ]

    _CLSID_ENUMERATOR = GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
    _CLSID_POLICY = GUID("{870af99c-171d-4f9e-af0d-e63df40c2bc9}")


def available() -> bool:
    return _OK


def _enumerator():
    comtypes.CoInitialize()
    return comtypes.CoCreateInstance(_CLSID_ENUMERATOR, IMMDeviceEnumerator, comtypes.CLSCTX_ALL)


def _name(dev) -> str:
    try:
        return dev.OpenPropertyStore(0).GetValue(PKEY_FRIENDLY_NAME).pwszVal or ""
    except Exception:
        return ""


def capture_devices() -> list[tuple[str, str]]:
    """[(device_id, friendly_name)] of active recording devices."""
    coll = _enumerator().EnumAudioEndpoints(E_CAPTURE, DEVICE_STATE_ACTIVE)
    out = []
    for i in range(coll.GetCount()):
        d = coll.Item(i)
        out.append((d.GetId(), _name(d)))
    return out


def current_default() -> tuple[str, str]:
    d = _enumerator().GetDefaultAudioEndpoint(E_CAPTURE, 0)
    return d.GetId(), _name(d)


def set_default(device_id: str) -> None:
    policy = comtypes.CoCreateInstance(_CLSID_POLICY, IPolicyConfig, comtypes.CLSCTX_ALL)
    for role in ROLES:
        policy.SetDefaultEndpoint(device_id, role)


def find_cable() -> tuple[str, str] | None:
    for dev_id, name in capture_devices():
        if "cable output" in name.lower():
            return dev_id, name
    return None


def open_sound_panel() -> None:
    subprocess.Popen(["control", "mmsys.cpl,,1"])
