"""Bounded evidence I/O through held, non-reparse handles inside a trusted root.

The controller owns the root and its ancestors. This is not an OS sandbox for
an attacker with permission to replace that trust anchor or alter this process.
"""
from contextlib import ExitStack
import os
from pathlib import Path, PureWindowsPath
import stat


class UnsafePath(ValueError):
    pass


def _paths(reference, root, allow_root=False):
    if root is None:
        raise UnsafePath('host-selected root required')
    root = Path(os.path.abspath(root))
    raw = os.fspath(reference)
    raw = raw[5:] if raw.startswith('file:') else raw
    windows = PureWindowsPath(raw)
    candidate = Path(raw)
    if ('..' in windows.parts or '..' in candidate.parts or '\x00' in raw
            or (os.name != 'nt' and (windows.drive or '\\' in raw))):
        raise UnsafePath('invalid evidence path')
    candidate = candidate if candidate.is_absolute() else root / candidate
    try:
        relative = candidate.relative_to(root)
    except ValueError as e:
        raise UnsafePath('path outside authorized root') from e
    if (not relative.parts and not allow_root) or any(':' in p for p in relative.parts):
        raise UnsafePath('invalid evidence file name')
    if os.name == 'nt' and (root.drive.startswith('\\\\') or raw.startswith('\\\\')):
        raise UnsafePath('network/device paths are not evidence roots')
    return root, candidate, relative


def _reject_link(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
        raise UnsafePath('symbolic links and reparse points are forbidden')


def contained_path(reference, root, must_exist=True):
    """Static checks only; read_bytes/write_bytes retain handles for actual I/O."""
    root, candidate, relative = _paths(reference, root, allow_root=True)
    for item in [*reversed(root.parents), root]:
        _reject_link(item)
    for index in range(1, len(relative.parts) + 1):
        try:
            _reject_link(root.joinpath(*relative.parts[:index]))
        except FileNotFoundError:
            if must_exist:
                raise
            break
    return candidate


if os.name == 'nt':
    import ctypes
    from ctypes import wintypes
    import msvcrt

    _kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    _kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    _kernel.CreateFileW.restype = wintypes.HANDLE
    _kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel.CloseHandle.restype = wintypes.BOOL
    _kernel.GetFinalPathNameByHandleW.argtypes = [wintypes.HANDLE, wintypes.LPWSTR,
                                               wintypes.DWORD, wintypes.DWORD]
    _kernel.GetFinalPathNameByHandleW.restype = wintypes.DWORD

    def _win_open(path, directory=False, write=False, exclusive=False):
        # No write/delete sharing: opened directories cannot be replaced or
        # turned into junctions while their descendants are being accessed.
        access = 0x80000000 | (0x40000000 if write else 0)
        flags = 0x00200000 | (0x02000000 if directory else 0)  # OPEN_REPARSE_POINT
        handle = _kernel.CreateFileW(str(path), access, 1, None,
                                     1 if exclusive else 4 if write else 3, flags, None)
        if handle == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        return handle

    def _win_final(handle):
        buffer = ctypes.create_unicode_buffer(32768)
        size = _kernel.GetFinalPathNameByHandleW(handle, buffer, len(buffer), 0)
        if not size or size >= len(buffer):
            raise ctypes.WinError(ctypes.get_last_error())
        value = buffer.value
        if value.startswith('\\\\?\\UNC\\'):
            value = '\\\\' + value[8:]
        elif value.startswith('\\\\?\\'):
            value = value[4:]
        return Path(value)


def _open_fd(reference, root, stack, write=False, exclusive=False):
    root, candidate, relative = _paths(reference, root)
    # Reject reparse trust anchors, including intermediate root ancestors.
    for ancestor in [*reversed(root.parents), root]:
        _reject_link(ancestor)
    if os.name == 'nt':
        directory = root
        for index in range(len(relative.parts)):
            handle = _win_open(directory, directory=True)
            stack.callback(_kernel.CloseHandle, handle)
            _reject_link(directory)
            if _win_final(handle) != directory:
                raise UnsafePath('directory identity changed')
            if index + 1 < len(relative.parts):
                directory /= relative.parts[index]
                if write:
                    directory.mkdir(exist_ok=True)
        # All parent directories remain locked until the file handle closes.
        handle = _win_open(candidate, write=write, **({'exclusive': True} if exclusive else {}))
        try:
            if _win_final(handle) != candidate:
                raise UnsafePath('opened file escaped authorized path')
            _reject_link(candidate)
            fd = msvcrt.open_osfhandle(handle, os.O_BINARY | (os.O_RDWR if write else os.O_RDONLY))
        except BaseException:
            _kernel.CloseHandle(handle)
            raise
        stack.callback(os.close, fd)
    else:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        parent = os.open(root.anchor, flags)
        stack.callback(os.close, parent)
        for index, part in enumerate([*root.parts[1:], *relative.parts[:-1]]):
            if write and index >= len(root.parts) - 1:
                try:
                    os.mkdir(part, dir_fd=parent)
                except FileExistsError:
                    pass
            parent = os.open(part, flags, dir_fd=parent)
            stack.callback(os.close, parent)
        mode = os.O_NOFOLLOW | os.O_NONBLOCK | (os.O_RDWR | os.O_CREAT if write else os.O_RDONLY)
        if exclusive:
            mode |= os.O_EXCL
        fd = os.open(relative.name, mode, 0o600, dir_fd=parent)
        stack.callback(os.close, fd)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise UnsafePath('regular, non-hardlinked evidence file required')
    return fd


def read_bytes(reference, root, max_bytes=1_000_000):
    with ExitStack() as stack:
        fd = _open_fd(reference, root, stack)
        before = os.fstat(fd)
        if before.st_size > max_bytes:
            raise UnsafePath('evidence exceeds size bound')
        chunks, remaining = [], max_bytes + 1
        while remaining:
            chunk = os.read(fd, min(remaining, 65536))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        after = os.fstat(fd)
        if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
            raise UnsafePath('evidence changed during read')
        data = b''.join(chunks)
        if len(data) > max_bytes:
            raise UnsafePath('evidence exceeds size bound')
        return data


def write_bytes(reference, data, root, max_bytes=1_000_000, exclusive=False):
    if len(data) > max_bytes:
        raise UnsafePath('output exceeds size bound')
    with ExitStack() as stack:
        fd = _open_fd(reference, root, stack, write=True, exclusive=exclusive)
        os.ftruncate(fd, 0)
        remaining = memoryview(data)
        while remaining:
            written = os.write(fd, remaining)
            if written <= 0:
                raise OSError('output write made no progress')
            remaining = remaining[written:]
