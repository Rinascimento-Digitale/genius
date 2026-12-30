import json
import os
from pathlib import Path

import pytest

CONTRACT_PATH = Path(__file__).with_name("public_contract.json")
RECORD_VARIABLE = "RECORD_PUBLIC_CONTRACT"


def canonical(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False)


def read_contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def record_section(section: str, actual: dict) -> None:
    contract = read_contract() if CONTRACT_PATH.exists() else {}
    contract[section] = actual
    CONTRACT_PATH.write_text(canonical(contract) + "\n", encoding="utf-8", newline="\n")
    pytest.fail(f"recorded '{section}' in {CONTRACT_PATH.name}: unset {RECORD_VARIABLE} and run again", pytrace=False)


def rendered(entries: dict, name: str) -> str:
    return canonical(entries[name]) if name in entries else "<absent>"


def assert_matches_contract(section: str, actual: dict) -> None:
    if os.environ.get(RECORD_VARIABLE) == "1":
        record_section(section, actual)
    expected = read_contract().get(section, {})
    differences = [
        f"--- {name}\nexpected: {rendered(expected, name)}\nactual: {rendered(actual, name)}"
        for name in sorted(expected.keys() | actual.keys())
        if rendered(expected, name) != rendered(actual, name)
    ]
    if differences:
        pytest.fail("\n".join([f"public contract changed in '{section}'", *differences]), pytrace=False)
