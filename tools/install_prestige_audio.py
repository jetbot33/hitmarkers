"""Install only the verified graduation synchronization and preview update on macOS."""
import hashlib
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

REF = "5474d56b78a04e3cc639832ba3221e5154ba871a"
FILES = {
    "graduation_sync.py": ("92a2e9689f45664e7bdc07a13a11852de5f39a7d", "07251426920e6d741a4c75c039e5ce3652b6a820"),
    "reviewer.py": ("4eaadba9a9feb43eb272828629b6cf086f1085b3", "8ef387f4f33378141b114f83a6f8150edf847e91"),
}


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def snapshot(root):
    result = {}
    for name, allowed in FILES.items():
        path = root / name
        if not path.is_file() or path.is_symlink():
            raise RuntimeError("Missing or unexpected file: " + name)
        data = path.read_bytes()
        if blob(data) not in allowed:
            raise RuntimeError("Unrecognized installed version: " + name + ". No files changed.")
        result[name] = data
    return result


def fetch():
    result = {}
    for name, (_, expected) in FILES.items():
        url = f"https://raw.githubusercontent.com/jetbot33/hitmarkers/{REF}/src/hitmarkers/{name}"
        with urlopen(url, timeout=20) as response:
            data = response.read(1000000)
        if blob(data) != expected:
            raise RuntimeError("Downloaded source did not match verified revision: " + name)
        compile(data, name, "exec")
        result[name] = data
    return result


def require_anki_closed():
    # Read-only process check. Never close or reopen the user's app.
    result = subprocess.run(["/usr/bin/pgrep", "-ix", "Anki"],
                            capture_output=True, text=True, timeout=10)
    if result.returncode == 0:
        raise RuntimeError("Quit Anki manually (Command+Q), then rerun. No files changed.")
    if result.returncode != 1:
        raise RuntimeError("Could not verify Anki is closed. No files changed.")


def atomic_write(path, data):
    fd, name = tempfile.mkstemp(prefix=".hitmarkers-update-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.chmod(name, path.stat().st_mode & 0o777)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def install(root, backup, old, new):
    backup.mkdir(parents=True, exist_ok=False)
    for name, data in old.items():
        (backup / name).write_bytes(data)
    changed = []
    try:
        for name in FILES:
            if (root / name).read_bytes() != old[name]:
                raise RuntimeError("Files changed while preparing the update.")
            if old[name] != new[name]:
                atomic_write(root / name, new[name])
                changed.append(name)
        for name in FILES:
            if blob((root / name).read_bytes()) != FILES[name][1]:
                raise RuntimeError("Readback verification failed: " + name)
    except Exception:
        for name in reversed(changed):
            atomic_write(root / name, old[name])
        raise


def main():
    if sys.platform != "darwin":
        raise RuntimeError("This installer is for macOS only.")
    root = Path.home() / "Library/Application Support/Anki2/addons21/1776869150"
    require_anki_closed()
    old = snapshot(root)
    new = fetch()
    if old == new:
        print("PASS — update already installed. Restart Anki if necessary.")
        return
    require_anki_closed()
    if snapshot(root) != old:
        raise RuntimeError("Installed files changed while preparing the update.")
    backup = root.parent.parent / "hitmarkers-backups" / ("graduation-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    install(root, backup, old, new)
    print("PASS — Prestige audio update installed and verified.")
    print("Backup: " + str(backup))
    print("Preview: Tools > Hitmarkers: Test Prestige audio")
    print("Open Anki manually when ready.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("STOPPED — " + str(exc), file=sys.stderr)
        sys.exit(1)
