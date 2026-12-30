"""Validate the package using the pinned application reader before export."""
import json
import os
import subprocess
import tempfile
from pathlib import Path
import sys

from build_language_pack import (CANDIDATE, ENTRY, EXPECTED, INDEX, META, VERSION,
                                 check_archive, digest, require, target)

sys.path.insert(0, str(Path("upstream").resolve()))
from pokeldn.app import plugin_store  # noqa: E402

RAW = "https://raw.githubusercontent.com/jimmyorz/pokeldn-plugins-zhTW/main"


def smoke_test(path, previous=None):
    with tempfile.TemporaryDirectory() as data:
        env = dict(os.environ, POKELDN_DATA=data, POKELDN_PLUGINS="",
                   PYTHONPATH=str(Path("upstream").resolve()))
        for item in ([previous, path] if previous else [path]):
            subprocess.run([sys.executable, "-c", """
import json, sys
from pokeldn.app import paths, plugin_store
package = plugin_store.read(sys.argv[1])
plugin_store.install(package)
settings = paths.DATA / "settings.json"
if not settings.exists():
    settings.write_text(json.dumps({"plugins": [package.id]}))
""", str(item)], env=env, check=True)
        subprocess.run([sys.executable, "-c", """
import sys
from pokeldn.app import i18n, plugin_store
plugin = plugin_store.installed(sys.argv[1])
i18n.select(sys.argv[1])
if not plugin or plugin.version != sys.argv[2] or i18n.locale() != "zh-TW":
    raise SystemExit("Installed language pack did not load")
""", META["id"], VERSION], env=env, check=True)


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
    smoke_test(package)
    if mode == "verify":
        require(all(ENTRY.get(k) == v for k, v in fields.items()), "Published Sources mismatch")
        print(f"Verified published {path}. No new artifact.")
        return
    previous = Path("packages") / f"pokeldn-zh-TW-{ENTRY['version']}.pokeplugin"
    require(digest(previous.read_bytes()) == ENTRY["sha256"] and
            plugin_store.read(str(previous)).key == parsed.key, "Previous package or signer mismatch")
    smoke_test(package, previous)
    index = dict(INDEX, plugins=[dict(ENTRY, **fields)])
    output = Path("dist")
    output.mkdir()
    (output / path.parent).mkdir()
    (output / path).write_bytes(data)
    (output / "pokeldn-source.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as stream:
            print(f"sha256={fields['sha256']}", file=stream)
    print(f"Verified {path} SHA-256 {fields['sha256']}")


if __name__ == "__main__":
    main()
