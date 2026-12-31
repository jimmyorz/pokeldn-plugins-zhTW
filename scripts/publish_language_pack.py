"""Publish only the exact dev tree and outputs verified by the read-only job."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


def git(*args, data=None):
    return subprocess.check_output(["git", *args], input=data)


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def prepare(main, dev, version, sha):
    check(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version), "Invalid version")
    package = f"packages/pokeldn-zh-TW-{version}.pokeplugin"
    payload = (Path("dist") / package).read_bytes()
    check(hashlib.sha256(payload).hexdigest() == sha, "Artifact hash mismatch")
    source = "pokeldn-source.json"
    index = json.loads(git("show", f"{main}:{source}"))
    entry, = index["plugins"]
    reference = "reference/upstream.json"
    ref = json.loads(git("show", f"{dev}:{reference}"))
    raw = "https://raw.githubusercontent.com/jimmyorz/pokeldn-plugins-zhTW/main"
    check(entry["version"] != version and not git("ls-tree", dev, "--", package),
          "Version already published")
    entry.update(version=version, api=ref["plugin_api"], download=f"{raw}/{package}",
                 size=len(payload), sha256=sha, icon=f"{raw}/language-pack/icon.png")
    check(json.loads((Path("dist") / source).read_bytes()) == index, "Artifact Sources mismatch")
    check(entry["download"].encode() in git("show", f"{dev}:README.md"), "Wrong README link")
    ref.update(package_version=version, package_sha256=sha)
    validation = "docs/validation.md"
    report = git("show", f"{dev}:{validation}").decode()
    replacements = {
        "{{package_size}}": f"{len(payload):,}",
        "{{package_sha256}}": sha,
        "{{package_checks}}": "通過封裝、簽章、全新安裝、舊版升級及新程序載入驗證。",
    }
    for marker, result in replacements.items():
        check(report.count(marker) == 1, f"Expected one {marker} in {validation}")
        report = report.replace(marker, result)
    return {package: payload, source: encode(index), reference: encode(ref), validation: report.encode()}


def publish():
    main, dev = os.environ["GITHUB_SHA"], os.environ["DEV_SHA"]
    version = os.environ["VERSION"]
    for branch, expected in (("main", main), ("dev", dev)):
        check(re.fullmatch("[0-9a-f]{40}", expected) and
              git("rev-parse", f"refs/remotes/origin/{branch}").decode().strip() == expected,
              f"{branch} changed during build")
    git("merge-base", "--is-ancestor", main, dev)
    changes = prepare(main, dev, version, os.environ["PACKAGE_SHA256"])
    # Build from Git objects without executing or checking out any dev scripts.
    git("read-tree", dev)
    for path, data in changes.items():
        blob = git("hash-object", "-w", "--stdin", data=data).decode().strip()
        git("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}")
    tree = git("write-tree").decode().strip()
    # The reviewed dev tip describes the entire pending release.
    message = git("log", "-1", "--format=%B", dev).decode().rstrip("\n")
    title, _, body = message.partition("\n\n")
    check(title == f"Update language pack to {version}" and body.strip(),
          "Expected a reviewed dev commit message for this version")
    commit = git("-c", "user.name=github-actions[bot]", "-c",
                 "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                 "commit-tree", tree, "-p", main, "-m", message).decode().strip()
    # Only dev is rewritten. Both leases protect against concurrent changes.
    git("push", "--atomic", f"--force-with-lease=refs/heads/main:{main}",
        f"--force-with-lease=refs/heads/dev:{dev}", "origin",
        f"{commit}:refs/heads/main", f"{commit}:refs/heads/dev")
    print(f"Published {version} at {commit}")


if __name__ == "__main__":
    publish()
