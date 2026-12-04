"""Prepare a distribution copy of the approved checkpoint without local paths.

Only BINUNICODE metadata strings are changed. All other ZIP entries (including
tensor storage) remain byte-identical. Never overwrites the source or destination.
"""
import argparse
import hashlib
import json
import pickletools
import re
import struct
import zipfile
from pathlib import Path

SOURCE_SHA256 = "7016d11c691c8c85cd45407cc1967e130a6f0a1d7bbe0549f417b8e3af736411"
LOCAL_PATH = re.compile(r"(?:(?<![a-zA-Z])[A-Za-z]:[\\/]|/Users/|/home/)")


def prepare(source: Path, destination: Path):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the original approved checkpoint.")
    if destination.exists() or source.resolve() == destination.resolve():
        raise ValueError("Destination must be a new file.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(source) as original:
        entry = next(n for n in original.namelist() if n.endswith("/data.pkl"))
        payload = original.read(entry)
        operations = list(pickletools.genops(payload))
        if any(op.name == "FRAME" for op, value, pos in operations):
            raise ValueError("Framed pickle is outside this narrowly scoped tool.")
        edits = []
        for index, (op, value, pos) in enumerate(operations):
            if not isinstance(value, str) or not LOCAL_PATH.search(value):
                continue
            if op.name != "BINUNICODE":
                raise ValueError("Unexpected string encoding.")
            neutral = ("artifacts/" + value.replace("\\", "/").rsplit("/", 1)[-1]).encode("utf-8")
            end = operations[index + 1][2]
            edits.append((pos, end, b"X" + struct.pack("<I", len(neutral)) + neutral))
        if len(edits) != 6:
            raise ValueError("Unexpected metadata; review before changing the checkpoint.")
        for start, end, replacement in reversed(edits):
            payload = payload[:start] + replacement + payload[end:]
        assert not any(isinstance(v, str) and LOCAL_PATH.search(v)
                       for op, v, pos in pickletools.genops(payload))
        with zipfile.ZipFile(destination, "w") as output:
            for info in original.infolist():
                output.writestr(info, payload if info.filename == entry else original.read(info.filename))
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(destination) as output:
        assert original.namelist() == output.namelist()
        unchanged = [n for n in original.namelist() if n != entry]
        assert all(original.read(n) == output.read(n) for n in unchanged)
    return {
        "source_sha256": SOURCE_SHA256,
        "distribution_sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
        "metadata_strings_redacted": len(edits),
        "other_zip_entries_byte_identical": len(unchanged),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.destination), indent=2))
