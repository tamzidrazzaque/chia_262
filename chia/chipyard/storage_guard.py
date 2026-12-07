"""Keep a small allocated reserve for recording result-write failures."""

from contextlib import contextmanager
import errno
import os
from pathlib import Path
import shutil
import tempfile
import threading

MIN_FREE_BYTES = 8 * 1024**3
_ACTIVE = []
_LOCK = threading.Lock()


class StorageUnavailable(RuntimeError):
    """A completed result must be preserved before any further dispatch."""


def _contains(root, path):
    return Path(path).resolve().is_relative_to(root)


@contextmanager
def result_write_reserve(directory, reserve_bytes=64 * 1024**2, minimum_free_bytes=MIN_FREE_BYTES):
    """Reserve real blocks for failure metadata, and release them on exit.

    The reserve is opt-in for a controller's own directory. It never changes
    filesystem/Ray thresholds or other users' files. Successful measurements
    remain checkpointed on their FPGA worker independently of this reserve.
    """
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(directory).free < minimum_free_bytes + reserve_bytes:
        raise StorageUnavailable('insufficient local space before controller launch')
    reserve = tempfile.NamedTemporaryFile(dir=directory, prefix='.result-write-reserve-', delete=False)
    path = Path(reserve.name)
    entry = {'root': directory, 'file': reserve, 'path': path, 'spent': False,
             'minimum_free_bytes': minimum_free_bytes}
    try:
        os.posix_fallocate(reserve.fileno(), 0, reserve_bytes)
        with _LOCK:
            _ACTIVE.append(entry)
        yield
    finally:
        with _LOCK:
            if entry in _ACTIVE:
                _ACTIVE.remove(entry)
        info = os.fstat(reserve.fileno())
        reserve.close()
        if path.exists() and not path.is_symlink() and path.stat().st_ino == info.st_ino:
            path.unlink()


def release_for_write_failure(path, error):
    """Free only this process's matching reserve after ENOSPC/EDQUOT."""
    if error.errno not in (errno.ENOSPC, errno.EDQUOT):
        return False
    with _LOCK:
        for entry in reversed(_ACTIVE):
            if not entry['spent'] and _contains(entry['root'], path):
                os.ftruncate(entry['file'].fileno(), 0)
                entry['spent'] = True
                return True
    return False


def check_before_dispatch(directory):
    """Refuse new hardware work if an opted-in controller loses headroom."""
    with _LOCK:
        for entry in _ACTIVE:
            if _contains(entry['root'], directory) and (entry['spent'] or
                    shutil.disk_usage(directory).free < entry['minimum_free_bytes']):
                raise StorageUnavailable('local storage headroom lost; completed results retained, no further FPGA job dispatched')
