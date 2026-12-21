"""One generic, local-machine credential for the current Windows user."""
import ctypes as c
from ctypes import wintypes as w
import sys

TARGET = "TEO/GuildWars2/Wallet"
GENERIC = 1
LOCAL_MACHINE = 2
NOT_FOUND = 1168


class Credential(c.Structure):
    _fields_ = [
        ("Flags", w.DWORD), ("Type", w.DWORD), ("TargetName", w.LPWSTR),
        ("Comment", w.LPWSTR), ("LastWritten", w.FILETIME),
        ("CredentialBlobSize", w.DWORD), ("CredentialBlob", c.c_void_p),
        ("Persist", w.DWORD), ("AttributeCount", w.DWORD),
        ("Attributes", c.c_void_p), ("TargetAlias", w.LPWSTR), ("UserName", w.LPWSTR),
    ]


Pointer = c.POINTER(Credential)


def _api():
    if sys.platform != "win32":
        raise OSError("Windows Credential Manager required")
    api = c.WinDLL("Advapi32.dll", use_last_error=True)
    api.CredReadW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, c.POINTER(Pointer)]
    api.CredWriteW.argtypes = [Pointer, w.DWORD]
    api.CredDeleteW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD]
    api.CredFree.argtypes = [c.c_void_p]
    api.CredFree.restype = None
    return api


def save(key):
    api = _api()
    raw = c.create_string_buffer(key.encode("utf-16-le"))
    entry = Credential(Type=GENERIC, TargetName=TARGET, UserName="GW2 Wallet",
                       Persist=LOCAL_MACHINE, CredentialBlobSize=c.sizeof(raw) - 1,
                       CredentialBlob=c.addressof(raw))
    try:
        if not api.CredWriteW(c.byref(entry), 0):
            raise c.WinError(c.get_last_error())
    finally:
        c.memset(raw, 0, c.sizeof(raw))


def read():
    api = _api()
    pointer = Pointer()
    if not api.CredReadW(TARGET, GENERIC, 0, c.byref(pointer)):
        error = c.get_last_error()
        if error == NOT_FOUND:
            return None
        raise c.WinError(error)
    try:
        item = pointer.contents
        if not item.CredentialBlob or not 0 < item.CredentialBlobSize <= 2048:
            raise OSError("Invalid wallet credential")
        return c.string_at(item.CredentialBlob, item.CredentialBlobSize).decode("utf-16-le")
    finally:
        api.CredFree(pointer)


def forget():
    api = _api()
    if not api.CredDeleteW(TARGET, GENERIC, 0):
        error = c.get_last_error()
        if error != NOT_FOUND:
            raise c.WinError(error)
