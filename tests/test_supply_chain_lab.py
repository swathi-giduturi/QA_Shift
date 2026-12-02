"""Supply-chain and guardrail-rate labs (lesson 11.6). Pure Python; nothing is installed or downloaded.
The malicious pickle only calls print, and it is scanned, never loaded, except in the one test
that proves a restricted unpickler refuses it."""

import json
import pickle
import struct

import pytest

from tool_labs.supply_chain.checks import (RestrictedUnpickler, ai_bom, edit_distance, make_safetensors,
                                           pickle_verdict, read_safetensors_header, typosquat_suspects)
from tool_labs.supply_chain.guard_rates import rates


class Harmless:
    def __reduce__(self):
        return (print, ("pickle ran code",))


def test_scanner_flags_a_pickle_that_would_call_a_function_without_running_it(capsys):
    data = pickle.dumps(Harmless())
    verdict = pickle_verdict(data)
    assert "builtins.print" in verdict["imports"] and verdict["verdict"] == "block"
    assert capsys.readouterr().out == ""  # scanning ran nothing


def test_plain_data_pickle_has_no_imports():
    assert pickle_verdict(pickle.dumps({"a": [1, 2, 3]}))["imports"] == []


def test_restricted_unpickler_refuses_the_same_payload(capsys):
    import io

    with pytest.raises(pickle.UnpicklingError, match="forbidden"):
        RestrictedUnpickler(io.BytesIO(pickle.dumps(Harmless()))).load()
    assert capsys.readouterr().out == ""


def test_safetensors_roundtrip_and_validation():
    good = make_safetensors({"w": ("F32", [2], b"\x00" * 8), "b": ("F32", [1], b"\x00" * 4)})
    header = read_safetensors_header(good)
    assert header["w"]["shape"] == [2] and header["b"]["data_offsets"] == [8, 12]


@pytest.mark.parametrize("mutate", [
    lambda b: b[:5],                                        # truncated
    lambda b: struct.pack("<Q", 10**12) + b[8:],            # absurd header length
    lambda b: b[:-4],                                       # buffer shorter than offsets
    lambda b: b + b"\x00",                                  # hole at the end
])
def test_safetensors_rejects_malformed_files(mutate):
    good = make_safetensors({"w": ("F32", [2], b"\x00" * 8)})
    with pytest.raises(ValueError):
        read_safetensors_header(mutate(good))


def test_safetensors_rejects_overlapping_tensors():
    header = {"a": {"dtype": "U8", "shape": [4], "data_offsets": [0, 4]},
              "b": {"dtype": "U8", "shape": [4], "data_offsets": [2, 6]}}
    blob = json.dumps(header).encode()
    with pytest.raises(ValueError, match="overlap"):
        read_safetensors_header(struct.pack("<Q", len(blob)) + blob + b"\x00" * 6)


def test_typosquat_suspects():
    known = {"requests", "numpy", "pydantic", "fastapi", "httpx"}
    assert typosquat_suspects("requets", known)[0] == ("requests", 1)
    assert typosquat_suspects("reqeusts", known)[0][0] == "requests"
    assert typosquat_suspects("requests", known) == []         # the real name is fine
    assert typosquat_suspects("my-own-internal-tool", known) == []
    assert edit_distance("kitten", "sitting") == 3


def test_ai_bom_shape():
    bom = ai_bom("demo", {"httpx": "0.27.0"}, [{"name": "llama3.2", "sha256": "ab" * 32}],
                 [{"name": "ml-train", "sha256": "cd" * 32}])
    assert bom["bomFormat"] == "CycloneDX" and bom["specVersion"] == "1.6"
    assert [c["type"] for c in bom["components"]] == ["library", "machine-learning-model", "data"]
    assert all(c["name"] for c in bom["components"])


def test_guard_rates_clean_and_planted():
    clean = rates(())
    assert clean["fn"] == 1 and clean["fp"] == 0
    assert rates(("guard_injection_bypass",))["fn"] > clean["fn"]
    assert rates(("guard_overblock",))["fp"] > 0
