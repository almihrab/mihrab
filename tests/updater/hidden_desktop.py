# -*- coding: utf-8 -*-
"""يشغّل برنامجًا له نوافذُ على سطح مكتبٍ مستقلٍّ لا يُرى، ويعيد ما قرأه `drive.ps1` فيها [UPD-09].

لماذا: نوافذُ أداة التحديث تعلو كلَّ شيء (‏topmost)، فاختبارُها على سطح المطوّر يقاطعه ويقاطعه المطوّر. وسطحُ
المكتب المستقلّ (‏CreateDesktop) يعزل الاثنين، على جهازه وعلى عدّاء CI سواء.
"""
import ctypes
import json
import os
import subprocess
import tempfile
from ctypes import wintypes as w

HERE = os.path.dirname(os.path.abspath(__file__))
_u = ctypes.WinDLL("user32", use_last_error=True)
_k = ctypes.WinDLL("kernel32", use_last_error=True)
_u.CreateDesktopW.restype = w.HANDLE
_u.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPCWSTR, w.LPVOID, w.DWORD, w.DWORD, w.LPVOID]
_u.CloseDesktop.argtypes = [w.HANDLE]
_GENERIC_ALL = 0x10000000


class _SI(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("r1", w.LPWSTR), ("lpDesktop", w.LPWSTR), ("lpTitle", w.LPWSTR)] + \
               [(n, w.DWORD) for n in ("x", "y", "xs", "ys", "xc", "yc", "fill", "flags")] + \
               [("show", w.WORD), ("cb2", w.WORD), ("r2", w.LPVOID), ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]


class _PI(ctypes.Structure):
    _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


_k.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, w.LPVOID, w.LPVOID, w.BOOL, w.DWORD, w.LPVOID, w.LPCWSTR,
                              ctypes.POINTER(_SI), ctypes.POINTER(_PI)]
_k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
_k.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
_k.CloseHandle.argtypes = [w.HANDLE]


def drive(exe, args, shots, press=(), timeout=120, lock=None, unlock=None):
    """يشغّل `exe`، ويضغط أزرارَ `press` بأسمائها على الترتيب، ويعيد {windows, exit, error}.

    و`lock` ملفٌّ يبقى مفتوحًا بلا مشاركةٍ حتّى يُضغط الزرُّ `unlock` (أو إلى آخر التشغيلة بلا `unlock`)."""
    with tempfile.TemporaryDirectory() as tmp:
        job, out = os.path.join(tmp, "job.json"), os.path.join(tmp, "out.json")
        with open(job, "w", encoding="utf-8") as f:
            json.dump({"exe": exe, "args": subprocess.list2cmdline(args), "press": list(press), "timeout": timeout,
                       "shots": shots, "out": out, "lock": lock, "unlock": unlock}, f, ensure_ascii=False)
        name = f"mihrab-updater-test-{os.getpid()}-{os.path.basename(shots)}"
        desk = _u.CreateDesktopW(name, None, None, 0, _GENERIC_ALL, None)
        if not desk:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            si, pi = _SI(), _PI()
            si.cb, si.lpDesktop = ctypes.sizeof(si), name
            cmd = subprocess.list2cmdline(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                           os.path.join(HERE, "drive.ps1"), "-Job", job])
            if not _k.CreateProcessW(None, ctypes.create_unicode_buffer(cmd), None, None, False, 0x08000000, None,
                                     None, ctypes.byref(si), ctypes.byref(pi)):
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                if _k.WaitForSingleObject(pi.process, (timeout + 60) * 1000):
                    _k.TerminateProcess(pi.process, 1)
                    return {"windows": [], "exit": None, "error": f"drive.ps1 لم ينته في {timeout + 60} ث"}
            finally:
                _k.CloseHandle(pi.process), _k.CloseHandle(pi.thread)
        finally:
            _u.CloseDesktop(desk)
        if not os.path.isfile(out):
            return {"windows": [], "exit": None, "error": "drive.ps1 لم يكتب نتيجة"}
        with open(out, encoding="utf-8") as f:
            return json.load(f)
