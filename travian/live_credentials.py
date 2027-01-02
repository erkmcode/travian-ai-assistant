"""Tek yetkili oyun hesabının Windows Kimlik Bilgileri Yöneticisi kaydı."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as win
from dataclasses import dataclass, field
import os


TARGET = "Travian AI Asistan/International 31/İncelemeA"
CRED_TYPE_GENERIC = 1
CRED_PERSIST_LOCAL_MACHINE = 2
ERROR_NOT_FOUND = 1168
MAX_BLOB_SIZE = 2560


@dataclass(frozen=True)
class Credentials:
    username: str = field(repr=False)
    password: str = field(repr=False)


class _Credential(ct.Structure):
    _fields_ = [
        ("Flags", win.DWORD), ("Type", win.DWORD), ("TargetName", win.LPWSTR), ("Comment", win.LPWSTR),
        ("LastWritten", win.FILETIME), ("CredentialBlobSize", win.DWORD), ("CredentialBlob", ct.c_void_p),
        ("Persist", win.DWORD), ("AttributeCount", win.DWORD), ("Attributes", ct.c_void_p),
        ("TargetAlias", win.LPWSTR), ("UserName", win.LPWSTR),
    ]


class WindowsCredentials:
    def __init__(self, target=TARGET):
        self.target = target

    @staticmethod
    def _api():
        if os.name != "nt":
            raise OSError("Kayıtlı giriş için Windows Kimlik Bilgileri Yöneticisi gerekli.")
        api = ct.WinDLL("Advapi32.dll", use_last_error=True)
        pointer = ct.POINTER(_Credential)
        api.CredReadW.argtypes = [win.LPCWSTR, win.DWORD, win.DWORD, ct.POINTER(pointer)]
        api.CredReadW.restype = win.BOOL
        api.CredWriteW.argtypes = [pointer, win.DWORD]
        api.CredWriteW.restype = win.BOOL
        api.CredDeleteW.argtypes = [win.LPCWSTR, win.DWORD, win.DWORD]
        api.CredDeleteW.restype = win.BOOL
        api.CredFree.argtypes = [ct.c_void_p]
        api.CredFree.restype = None
        return api

    @contextmanager
    def _record(self):
        api = self._api()
        pointer = ct.POINTER(_Credential)()
        if not api.CredReadW(self.target, CRED_TYPE_GENERIC, 0, ct.byref(pointer)):
            if ct.get_last_error() == ERROR_NOT_FOUND:
                yield None
                return
            raise OSError("Windows kayıtlı hesap bilgilerini okuyamadı.")
        try:
            yield pointer.contents
        finally:
            api.CredFree(pointer)

    def username(self):
        with self._record() as entry:
            return entry.UserName if entry else None

    def read(self):
        with self._record() as entry:
            if entry is None:
                return None
            if not entry.UserName or not entry.CredentialBlob or not 2 <= entry.CredentialBlobSize <= MAX_BLOB_SIZE:
                raise OSError("Kayıtlı giriş geçersiz. Hesap bilgilerini tekrar kaydedin.")
            try:
                password = ct.string_at(entry.CredentialBlob, entry.CredentialBlobSize).decode("utf-16-le")
            except UnicodeError:
                raise OSError("Kayıtlı parola okunamadı. Hesap bilgilerini tekrar kaydedin.") from None
            return Credentials(entry.UserName, password)

    def save(self, username, password):
        username = username.strip()
        if not username or len(username) > 256 or any(ch in username for ch in "\0\r\n"):
            raise ValueError("Kullanıcı adını veya e-posta adresini kontrol edin.")
        if not password or "\0" in password or "\r" in password or "\n" in password:
            raise ValueError("Parola alanını kontrol edin.")
        encoded = password.encode("utf-16-le")
        if len(encoded) > MAX_BLOB_SIZE:
            raise ValueError("Parola Windows kayıt sınırını aşıyor.")
        api = self._api()
        buffer = ct.create_string_buffer(encoded, len(encoded))
        entry = _Credential(Type=CRED_TYPE_GENERIC, TargetName=self.target, UserName=username,
                            Persist=CRED_PERSIST_LOCAL_MACHINE, CredentialBlobSize=len(buffer),
                            CredentialBlob=ct.addressof(buffer))
        try:
            if not api.CredWriteW(ct.byref(entry), 0):
                raise OSError("Windows hesap bilgilerini kaydedemedi.")
        finally:
            ct.memset(buffer, 0, len(buffer))

    def delete(self):
        api = self._api()
        if not api.CredDeleteW(self.target, CRED_TYPE_GENERIC, 0) and ct.get_last_error() != ERROR_NOT_FOUND:
            raise OSError("Windows kayıtlı hesap bilgilerini silemedi.")
