"""Verify and publish Barista's signed package tree without a signing key."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

SOURCE = "https://projectbarista.github.io/Barista/"
MIRROR = "https://betazay.github.io/Barista/"
KEY = Path(__file__).resolve().with_name("barista.gpg")
FINGERPRINT = "F8006F0E1A05DF681278EE055E51F16759FC98B9"
SITE = Path("site/Barista")
MIB = 1024 * 1024


def download(base, name, limit, generation=""):
    url = base + urllib.parse.quote(name, safe="/-_.~")
    if generation:
        url += "?rev=" + generation
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=45) as response:
                if not response.url.startswith(base):
                    raise ValueError(f"Unexpected redirect for {name}")
                data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError(f"Oversized response for {name}")
            return data
        except urllib.error.HTTPError as error:
            if error.code == 404 or attempt == 3:
                raise
            time.sleep(2 ** attempt)
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def verify(file):
    signature = str(file) + ".asc"
    result = subprocess.run(
        ["gpgv", "--status-fd", "1", "--keyring", str(KEY), signature, str(file)],
        capture_output=True, text=True, check=True)
    if re.search(r"^\[GNUPG:\] (EXPKEYSIG|EXPSIG|REVKEYSIG|KEYEXPIRED|SIGEXPIRED) ", result.stdout, re.M):
        raise ValueError(f"Invalid or expired signature for {file}")
    records = [line.split() for line in result.stdout.splitlines()
               if line.startswith("[GNUPG:] VALIDSIG ")]
    if len(records) != 1 or records[0][-1] != FINGERPRINT:
        raise ValueError(f"Unexpected signer for {file}")
    return int(records[0][4])


def entries(index):
    document = json.loads(index)
    files = document["files"]
    if document["schema"] != 1 or not isinstance(files, dict):
        raise ValueError("Unknown Barista manifest")
    required = {"barista.asc", "index.html", "install.sh", "updates/v1.json",
                "updates/windows-v1.json", "updates/windows-v1.json.asc"}
    if not required.issubset(files) or not all(
            any(name.startswith(prefix) for name in files) for prefix in ("apt/", "arch/", "rpm/")):
        raise ValueError("Incomplete Barista snapshot")
    total = 0
    for name, entry in files.items():
        if (not re.fullmatch(r"[a-zA-Z0-9_.+:/~-]+", name)
                or any(p in ("", ".", "..") or p.startswith(".") for p in name.split("/"))
                or name not in required and not name.startswith(("apt/", "arch/", "rpm/", "updates/"))):
            raise ValueError(f"Unexpected path {name!r}")
        size = entry["size"]
        if (type(size) is not int or not 0 <= size <= 100 * MIB
                or not re.fullmatch("[a-f0-9]{64}", entry["sha256"])):
            raise ValueError(f"Invalid metadata for {name}")
        total += size
    if total > 900 * MIB:
        raise ValueError("Snapshot exceeds the Barista Pages budget")
    return files


def copy_snapshot(base, index):
    files = entries(index)

    def copy(name):
        meta = files[name]
        data = download(base, name, meta["size"], meta["sha256"])
        if len(data) != meta["size"] or hashlib.sha256(data).hexdigest() != meta["sha256"]:
            raise ValueError(f"File verification failed for {name}")
        target = SITE / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(copy, files))
    verify(SITE / "updates/windows-v1.json")
    print(f"Verified {len(files)} files and the signed Windows feed.")


def prepare():
    SITE.mkdir(parents=True, exist_ok=False)
    manifest = SITE / "mirror-index.json"
    for name in ("mirror-index.json", "mirror-index.json.asc"):
        (SITE / name).write_bytes(download(SOURCE, name, 4 * MIB))
    signed_at = verify(manifest)
    index = manifest.read_bytes()
    digest = hashlib.sha256(index).hexdigest()
    try:
        previous = json.loads(download(MIRROR, "mirror-state.json", 1024))
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        previous = {}
    if signed_at < previous.get("signed_at", 0):
        raise ValueError("Refusing a snapshot older than the last publication")
    if previous.get("sha256") == digest:
        print("The existing mirror is up to date.")
        return False
    copy_snapshot(SOURCE, index)
    state = {"sha256": digest, "signed_at": signed_at}
    (SITE / "mirror-state.json").write_text(json.dumps(state) + "\n", encoding="utf-8")
    return True


if __name__ == "__main__":
    changed = prepare()
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"changed={str(changed).lower()}", file=output)
