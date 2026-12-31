"""Stage the eight distributable files. Keep the PEM out of upstream code."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tomllib
import zipfile

from Crypto.PublicKey import ECC
from Crypto.Signature import eddsa

SOURCE = Path("language-pack")
FILES = ("plugin.toml", "strings.toml", "messages.toml", "templates.toml",
         "terms.toml", "help.toml", "LICENSE", "icon.png")
EXPECTED = "ZP2X-THRM-26HS-XL2C"
META = tomllib.loads((SOURCE / "plugin.toml").read_text())
VERSION = META["version"]
INDEX = json.loads(Path("pokeldn-source.json").read_bytes())
ENTRY, = INDEX["plugins"]
REF = json.loads(Path("reference/upstream.json").read_bytes())
CANDIDATE = Path("candidate.pokeplugin")


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def version_tuple(value):
    require(re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", value),
            "Expected a numeric major.minor.patch version")
    return tuple(map(int, value.split(".")))


def target():
    require(META["id"] == ENTRY["id"] == "community-zh-tw" and META["locale"] == "zh-TW",
            "Unexpected plugin identity")
    require(META["api"] == REF["plugin_api"], "Plugins API mismatch")
    require(os.environ.get("ZHTW_FINGERPRINT") == EXPECTED, "Missing or unexpected fingerprint")
    current, published = version_tuple(VERSION), version_tuple(ENTRY["version"])
    path = Path("packages") / f"pokeldn-zh-TW-{VERSION}.pokeplugin"
    if current == published:
        require(path.is_file() and not path.is_symlink(), "Missing published package")
        return path, "verify"
    require(current > published and not path.exists() and not path.is_symlink(),
            "Refusing a downgrade or an existing package")
    return path, "build"


def check_archive(path, signed):
    with zipfile.ZipFile(path) as archive:
        names = sorted([*FILES, "plugin.sig"] if signed else FILES)
        require(sorted(archive.namelist()) == names, "Unexpected package contents")
        for name in FILES:
            require(archive.read(name) == (SOURCE / name).read_bytes(), f"Mismatch in {name}")


def prepare():
    _, mode = target()
    require(re.fullmatch("[a-f0-9]{40}", REF["commit"]), "Invalid upstream commit")
    strings = (SOURCE / "strings.toml").read_bytes()
    # Actions checks out dev under pending/ and only copies the package inputs and upstream.json.
    root = Path("pending") if os.environ.get("GITHUB_ACTIONS") == "true" else Path(".")
    reference = root / "reference/strings.zh-TW.toml"
    require(not reference.is_symlink() and reference.is_file() and reference.read_bytes() == strings,
            "Missing or mismatched reference/strings.zh-TW.toml; sync it with language-pack/strings.toml")
    require(digest(strings) == REF["chinese_sha256"],
            "Chinese reference hash mismatch")
    stage = Path("stage")
    stage.mkdir()
    for name in FILES:
        source = SOURCE / name
        require(source.is_file() and not source.is_symlink(), f"Invalid source {name}")
        shutil.copyfile(source, stage / name)
    print(f"commit={REF['commit']}\nversion={VERSION}\nmode={mode}")


def sign():
    _, mode = target()
    pem = os.environ.pop("ZHTW_SIGNING_KEY", "").strip()
    require(pem.startswith("-----BEGIN PRIVATE KEY-----"), "Missing or unsupported private PEM")
    try:
        key = ECC.import_key(pem)
    except (ValueError, TypeError, IndexError):
        raise SystemExit("Invalid private PEM") from None
    require(key.has_private() and key.curve == "Ed25519", "Expected an Ed25519 private key")
    public = key.public_key().export_key(format="raw")
    code = base64.b32encode(hashlib.sha256(public).digest()).decode()[:16]
    require(code == EXPECTED.replace("-", ""), "Signing key fingerprint mismatch")
    if mode == "verify":
        return
    check_archive(CANDIDATE, False)
    # pokeldn plugin signature v1. The upstream reader independently checks this.
    lines = sorted(f"{digest((SOURCE / name).read_bytes())}  {name}" for name in FILES)
    manifest = "\n".join(["pokeldn plugin signature 1", META["id"], VERSION, *lines])
    signature = eddsa.new(key, "rfc8032").sign(manifest.encode())
    record = {"key": base64.b64encode(public).decode(),
              "signature": base64.b64encode(signature).decode()}
    with zipfile.ZipFile(CANDIDATE, "a", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("plugin.sig", json.dumps(record))


if __name__ == "__main__":
    {"prepare": prepare, "sign": sign}[sys.argv[1]]()
