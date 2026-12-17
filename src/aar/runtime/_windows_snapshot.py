"""Publish one new Windows snapshot by handle, without replacing an existing file."""

from __future__ import annotations

import os
import stat
import uuid
from pathlib import Path


def publish_snapshot(destination: Path, content: bytes) -> None:
    import ctypes
    import msvcrt
    from ctypes import wintypes as w

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    create.restype = w.HANDLE
    update = kernel.SetFileInformationByHandle
    update.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD]
    update.restype = w.BOOL
    close = kernel.CloseHandle
    close.argtypes = [w.HANDLE]
    close.restype = w.BOOL
    invalid = w.HANDLE(-1).value

    # Deny delete sharing on the parent while creating and renaming the new file.
    open_existing, create_new = 3, 1
    backup_semantics, open_reparse_point = 0x02000000, 0x00200000
    share_read_write = 0x3
    parent = create(
        str(destination.parent), 0, share_read_write, None, open_existing,
        backup_semantics | open_reparse_point, None,
    )
    if parent == invalid:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        info = destination.parent.lstat()
        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise NotADirectoryError(destination.parent)
        if os.path.lexists(destination):
            raise FileExistsError(destination)
        temporary = destination.with_name(f".aar-snapshot-{uuid.uuid4().hex}.tmp")
        read_write_delete = 0xC0010000
        handle = create(str(temporary), read_write_delete, 0, None, create_new, 0, None)
        if handle == invalid:
            raise ctypes.WinError(ctypes.get_last_error())
        fd = None
        try:
            fd = msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
            data = memoryview(content)
            while data:
                count = os.write(fd, data[:1048576])
                if not count:
                    raise OSError("short snapshot write")
                data = data[count:]
            os.fsync(fd)
            identity = os.fstat(fd)
            name = str(destination).encode("utf-16-le")

            class Rename(ctypes.Structure):
                _fields_ = (
                    ("replace", w.BOOLEAN),
                    ("parent", w.HANDLE),
                    ("length", w.DWORD),
                    ("filename", w.WCHAR * (len(name) // 2 + 1)),
                )

            # FileRenameInfo with ReplaceIfExists=FALSE is the no-clobber commit point.
            rename = Rename(False, None, len(name), str(destination))
            if not update(handle, 3, ctypes.byref(rename), ctypes.sizeof(rename)):
                raise ctypes.WinError(ctypes.get_last_error())
        except BaseException:
            # FileDispositionInfo applies to this owned temporary handle only.
            disposition = w.BOOLEAN(True)
            update(handle, 4, ctypes.byref(disposition), ctypes.sizeof(disposition))
            raise
        finally:
            if fd is None:
                close(handle)
            else:
                os.close(fd)
        if not os.path.samestat(identity, destination.lstat()):
            raise OSError("the destination no longer names the published snapshot")
    finally:
        close(parent)
