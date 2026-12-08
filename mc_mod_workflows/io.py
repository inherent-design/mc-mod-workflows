"""Bounded inputs and durable, non-following output paths."""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import tempfile


class Refused(ValueError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def hashes(path):
    data = Path(path).read_bytes()
    return {"size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "sha512": hashlib.sha512(data).hexdigest()}


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise Refused("Duplicate JSON field: " + key)
        value[key] = item
    return value


def loads(data):
    return json.loads(data, object_pairs_hook=unique_object,
                      parse_constant=lambda value: (_ for _ in ()).throw(Refused("Non-finite JSON number")))


def read_json(path, maximum=2 * 1024 * 1024):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > maximum:
        raise Refused("Expected a bounded ordinary JSON file: " + str(path))
    return loads(path.read_bytes())


def relative(value):
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        raise Refused("Expected a relative POSIX path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(p in {"", ".", ".."} for p in value.split("/")) or ":" in value:
        raise Refused("Path must stay beneath its selected root: " + value)
    return path


def beneath(root, value, *, file=False):
    root = Path(root).resolve()
    path = root
    for part in relative(value).parts:
        path = path / part
        if path.is_symlink():
            raise Refused("Symbolic link is not an admitted input/output: " + value)
    if file and not path.is_file():
        raise Refused("Required ordinary file is missing: " + value)
    return path


def write_json(path, value, *, replace=False):
    path = Path(path)
    if path.is_symlink() or (path.exists() and not replace):
        raise Refused("Retained output already exists; inspect it before replacing: " + str(path))
    # Callers select a validated root; still refuse any existing symlink ancestor.
    for parent in path.parents:
        if parent.is_symlink():
            raise Refused("Output ancestor is a symbolic link: " + str(parent))
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = canonical(value) + b"\n"
    if not replace:
        with path.open("xb") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        return
    fd, name = tempfile.mkstemp(prefix=".result-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)
