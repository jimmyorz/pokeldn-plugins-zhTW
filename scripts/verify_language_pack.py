"""Validate the package using the pinned application reader before export."""
import json
from pathlib import Path
import sys

from build_language_pack import (CANDIDATE, ENTRY, EXPECTED, INDEX, META, VERSION,
                                 check_archive, digest, require, target)

sys.path.insert(0, str(Path("upstream").resolve()))
from pokeldn.app import plugin_store  # noqa: E402

RAW = "https://raw.githubusercontent.com/jimmyorz/pokeldn-plugins-zhTW/main"


def main():
    path, mode = target()
    package = path if mode == "verify" else CANDIDATE
    check_archive(package, True)
    data = package.read_bytes()
    parsed = plugin_store.read(str(package))
    require(parsed.key and plugin_store.fingerprint(parsed.key) == EXPECTED,
            "Missing signature or unexpected signer")
    fields = dict(version=VERSION, api=META["api"], download=f"{RAW}/{path}",
                  icon=f"{RAW}/language-pack/icon.png", sha256=digest(data), size=len(data))
    if mode == "verify":
        require(all(ENTRY.get(k) == v for k, v in fields.items()), "Published Sources mismatch")
        print(f"Verified published {path}. No new artifact.")
        return
    index = dict(INDEX, plugins=[dict(ENTRY, **fields)])
    output = Path("dist")
    output.mkdir()
    (output / path.parent).mkdir()
    (output / path).write_bytes(data)
    (output / "pokeldn-source.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n")
    print(f"Verified {path} SHA-256 {fields['sha256']}")


if __name__ == "__main__":
    main()
