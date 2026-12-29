"""Share only local search executables with temporary Pi profiles."""
import os
from pathlib import Path
import shutil
import sys


def search_binary(name):
    executable = shutil.which(name)
    if executable:
        return Path(executable)
    home = Path(os.environ.get("PI_CODING_AGENT_DIR", Path.home() / ".pi/agent"))
    binary = home / "bin" / name
    if binary.is_file() and os.access(binary, os.X_OK):
        return binary


def prepare_search(profile):
    """Make already-installed Pi search binaries available in a fresh offline profile."""
    for name in ("fd", "rg"):
        if shutil.which(name):
            continue
        binary = search_binary(name)
        if binary:
            (profile / "bin").mkdir(exist_ok=True)
            (profile / "bin" / name).symlink_to(binary.resolve())
        else:
            print(f"Warning: {name} unavailable in offline benchmark profile", file=sys.stderr)
