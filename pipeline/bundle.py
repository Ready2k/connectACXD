"""Content-addressed archive made exclusively from committed inputs."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZipInfo

from .config import require

INPUTS = (
    "infra",
    "pipeline",
    "acxd",
    "tests",
    "finops",
    "Makefile",
    "pyproject.toml",
    "uv.lock",
    "package.json",
    "package-lock.json",
)


def git(*args):
    return subprocess.check_output(["git", *args])


def bundle():
    require(not git("status", "--porcelain", "--", *INPUTS), "Commit release inputs first")
    revision = git("rev-parse", "HEAD").decode().strip()
    paths = git("ls-tree", "-rz", "--name-only", revision, "--", *INPUTS).decode().split("\0")
    stream = BytesIO()
    hashes = {}
    with ZipFile(stream, "w") as archive:
        for name in sorted(filter(None, paths)):
            require(".local." not in name and not Path(name).is_symlink(), "Unsafe release file")
            content = git("show", f"{revision}:{name}")
            hashes[name] = sha256(content).hexdigest()
            archive.writestr(ZipInfo(name), content)
        archive.writestr(
            ZipInfo("manifest.json"), json.dumps({"commit": revision, "files": hashes})
        )
    data = stream.getvalue()
    return sha256(data).hexdigest(), data
