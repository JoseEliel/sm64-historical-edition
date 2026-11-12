#!/usr/bin/env python3
"""Fetch only Athletic's pinned map assets; retain them locally, outside Git."""

import hashlib
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
REVISION = "036788323534737d27d2aa4b17f3c8ff08940013"
BASE = f"https://raw.githubusercontent.com/96flashbacks/showfloor/{REVISION}/levels/athletic/"
ASSETS = {
    "areas/1/1/model.inc.c": "f53530f0c1b3e06194a6425577ffa834ce93302d032a1a90a9a81f965a8b6a7a",
    "areas/1/collision.inc.c": "8234d7d704c39f7fe13cfb55f6cf1eab009ba3d87f0a204237c053b4bba1cbd5",
    "texture.inc.c": "87ddeedab00f48270a08a90e0ed48804920f1f3070e3accf68a1db30a4cbc391",
}
TEXTURE_MARKER = "// RGBA16 bytes in N64 order, independent of host endianness.\n"
CONVERTED_TEXTURE_SHA256 = "8605223c27e1b48b593532e9b473aee846d7282249f641552ec36c9ddddc2bdc"


def convert_textures(data):
    """The PC renderer reads big-endian bytes, not native unsigned shorts."""
    def convert(match):
        words = [int(value, 16) for value in re.findall(r"0x[0-9a-fA-F]+", match[2])]
        pixels = [byte for word in words for byte in (word >> 8, word & 255)]
        lines = ["    " + ", ".join(f"0x{v:02x}" for v in pixels[i:i + 16]) + ","
                 for i in range(0, len(pixels), 16)]
        return f"ALIGNED8 static const u8 {match[1]}[] = {{\n" + "\n".join(lines) + "\n};"

    converted, count = re.subn(
        r"static unsigned short (\w+)\[\] = \{(.*?)\};",
        convert, data.decode(), flags=re.S,
    )
    if count != 8:
        raise ValueError(f"Expected 8 Athletic textures, found {count}")
    return (TEXTURE_MARKER + converted).encode()


def main():
    pending = []
    for name, expected in ASSETS.items():
        path = ROOT / "levels/athletic" / name
        data = path.read_bytes() if path.exists() else None
        if (name == "texture.inc.c" and data
                and hashlib.sha256(data).hexdigest() == CONVERTED_TEXTURE_SHA256):
            continue
        if data is None or hashlib.sha256(data).hexdigest() != expected:
            with urllib.request.urlopen(BASE + name, timeout=30) as response:
                data = response.read()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Upstream checksum mismatch: {name}")
        if name == "texture.inc.c":
            data = convert_textures(data)
            if hashlib.sha256(data).hexdigest() != CONVERTED_TEXTURE_SHA256:
                raise ValueError("Converted Athletic texture checksum mismatch")
        pending.append((path, data))

    # Do not leave a partial import if a download or checksum check fails.
    for path, data in pending:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
    print("Athletic map assets ready (pinned showfloor revision).")


if __name__ == "__main__":
    main()
