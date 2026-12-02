import os
import logging
import shutil
from pathlib import Path
import stat
import time


def checkIfFolderExistsAndCreateIfNo(filepath):

    result = None

    folder = os.path.dirname(filepath)

    if folder:
        try:
            if not os.path.isdir(folder):
                os.makedirs(folder, exist_ok=True)
                logging.info("Created folder: " + folder)
                result = 'Success'
        except Exception as e:
            logging.critical("Could not create folder: " + folder)
            logging.critical("Exception Message: " + repr(e))
            result = 'Fail'

    return result


def _make_writable_and_retry(func, path, exc):
    """On Windows, read-only files block deletion; clear the flag and retry."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def delete_and_create_folder(path: str | Path, retries: int = 3, delay: float = 0.5) -> Path:
    path = Path(path).resolve()

    # Refuse obviously dangerous targets
    if path == path.anchor or path == Path.home():
        raise ValueError(f"Refusing to delete {path}")

    if path.is_symlink() or path.is_file():
        path.unlink()  # remove the link or file itself, never follow it
    elif path.is_dir():
        for attempt in range(retries):
            try:
                shutil.rmtree(path, onexc=_make_writable_and_retry)  # Python 3.12+
                break
            except FileNotFoundError:
                break  # removed by someone else in the meantime
            except PermissionError:
                if attempt == retries - 1:
                    raise
                time.sleep(delay)  # file briefly locked (antivirus, indexer, open handle)

    path.mkdir(parents=True, exist_ok=True)
    return path
