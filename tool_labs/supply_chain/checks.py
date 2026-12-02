"""Small, dependency-free supply-chain checks. They are teaching tools, not a security product."""

from __future__ import annotations

import hashlib
import io
import json
import pickle
import pickletools
import struct
from pathlib import Path
from typing import Any

# --- pickle ---------------------------------------------------------------------------------------
DANGEROUS_IMPORTS = {"os", "posix", "nt", "subprocess", "sys", "builtins", "socket", "shutil", "importlib"}
DANGEROUS_OPCODES = {"GLOBAL", "STACK_GLOBAL", "REDUCE", "INST", "OBJ", "NEWOBJ", "NEWOBJ_EX", "BUILD"}


def pickle_imports(data: bytes) -> list[str]:
    """Names a pickle would import, found by reading opcodes. Nothing is executed."""
    found: list[str] = []
    strings: list[str] = []
    for op, arg, _ in pickletools.genops(io.BytesIO(data)):
        if isinstance(arg, str) and op.name in {"SHORT_BINUNICODE", "BINUNICODE", "UNICODE", "BINSTRING",
                                                 "SHORT_BINSTRING", "STRING"}:
            strings.append(arg)
        if op.name == "GLOBAL":
            found.append(str(arg).replace(" ", "."))
        elif op.name == "STACK_GLOBAL" and len(strings) >= 2:
            found.append(f"{strings[-2]}.{strings[-1]}")
    return found


def pickle_verdict(data: bytes) -> dict[str, Any]:
    imports = pickle_imports(data)
    flagged = [i for i in imports if i.split(".")[0] in DANGEROUS_IMPORTS]
    return {"imports": imports, "flagged": flagged, "verdict": "block" if flagged else "review"}


class RestrictedUnpickler(pickle.Unpickler):
    """Allow only an explicit list of globals (the pattern in the Python documentation)."""
    ALLOWED = {("collections", "OrderedDict"), ("builtins", "set"), ("builtins", "frozenset")}

    def find_class(self, module: str, name: str) -> Any:
        if (module, name) in self.ALLOWED:
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"global '{module}.{name}' is forbidden")


# --- safetensors ----------------------------------------------------------------------------------
def read_safetensors_header(data: bytes, max_header: int = 100_000_000) -> dict[str, Any]:
    """Parse and validate a safetensors header: 8-byte little-endian length, then JSON.

    Never loads tensor data and never runs code. Raises ValueError on a malformed file."""
    if len(data) < 8:
        raise ValueError("file shorter than the 8-byte length field")
    (n,) = struct.unpack("<Q", data[:8])
    if n > max_header or 8 + n > len(data):
        raise ValueError("header length is larger than allowed or than the file")
    if not data[8:9] == b"{":
        raise ValueError("header must begin with '{'")
    header = json.loads(data[8:8 + n].decode("utf-8"))
    buffer_size = len(data) - 8 - n
    spans = []
    for name, info in header.items():
        if name == "__metadata__":
            continue
        begin, end = info["data_offsets"]
        if not 0 <= begin <= end <= buffer_size:
            raise ValueError(f"tensor {name!r} points outside the data buffer")
        spans.append((begin, end))
    spans.sort()
    if any(a_end > b_begin for (_, a_end), (b_begin, _) in zip(spans, spans[1:])):
        raise ValueError("tensor byte ranges overlap")
    if spans and (spans[0][0] != 0 or any(a_end != b_begin for (_, a_end), (b_begin, _) in zip(spans, spans[1:]))
                  or spans[-1][1] != buffer_size):
        raise ValueError("data buffer has holes")
    return header


def make_safetensors(tensors: dict[str, tuple[str, list[int], bytes]]) -> bytes:
    """Write a tiny safetensors file by hand: name -> (dtype, shape, raw bytes)."""
    header: dict[str, Any] = {}
    offset = 0
    for name, (dtype, shape, raw) in tensors.items():
        header[name] = {"dtype": dtype, "shape": shape, "data_offsets": [offset, offset + len(raw)]}
        offset += len(raw)
    blob = json.dumps(header, separators=(",", ":")).encode()
    return struct.pack("<Q", len(blob)) + blob + b"".join(r for _, _, r in tensors.values())


# --- typosquatting --------------------------------------------------------------------------------
def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def canonical(name: str) -> str:
    return name.lower().replace("_", "-").replace(".", "-")


def typosquat_suspects(dependency: str, known: set[str], max_distance: int = 2) -> list[tuple[str, int]]:
    """Known names within a small edit distance of `dependency` that are not the same package."""
    dep = canonical(dependency)
    if dep in {canonical(k) for k in known}:
        return []
    out = [(k, edit_distance(dep, canonical(k))) for k in known]
    return sorted([(k, d) for k, d in out if d <= max_distance], key=lambda x: x[1])


# --- AI-BOM ---------------------------------------------------------------------------------------
def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ai_bom(app_name: str, libraries: dict[str, str], models: list[dict[str, str]],
           datasets: list[dict[str, str]]) -> dict[str, Any]:
    """A minimal CycloneDX-shaped JSON document listing libraries, models and datasets."""
    components: list[dict[str, Any]] = []
    for name, version in sorted(libraries.items()):
        components.append({"type": "library", "name": name, "version": version,
                           "purl": f"pkg:pypi/{canonical(name)}@{version}"})
    for m in models:
        comp: dict[str, Any] = {"type": "machine-learning-model", "name": m["name"], "version": m.get("version", "")}
        if m.get("sha256"):
            comp["hashes"] = [{"alg": "SHA-256", "content": m["sha256"]}]
        if m.get("source"):
            comp["externalReferences"] = [{"type": "distribution", "url": m["source"]}]
        if m.get("license"):
            comp["licenses"] = [{"license": {"name": m["license"]}}]
        components.append(comp)
    for d in datasets:
        components.append({"type": "data", "name": d["name"], "version": d.get("version", ""),
                           "hashes": [{"alg": "SHA-256", "content": d["sha256"]}] if d.get("sha256") else []})
    return {"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
            "metadata": {"component": {"type": "application", "name": app_name}},
            "components": components}
