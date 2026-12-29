#!/usr/bin/env python3
"""Mirror official Tor Expert Bundles and official Tor GeoIP data to GitHub Releases."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlparse
from urllib.request import Request, urlopen

TOR_INDEX = "https://download.torproject.org/tor/"
GEOIP_INDEX = "https://tpo.pages.torproject.net/network-health/metrics/geoip-data/"
TOR_SIGNING_FINGERPRINT = "EF6E286DDA85EA2A4BA7DE684E2C6E8793298290"
TOR_SIGNING_KEY = (
    "https://keys.openpgp.org/vks/v1/by-fingerprint/"
    + TOR_SIGNING_FINGERPRINT
)
ROOT = Path(__file__).resolve().parents[1]
METADATA_FILE = ROOT / "metadata.json"
USER_AGENT = "TorMirror-GitHub-Actions/1.0"
TIMEOUT = 60
MAX_RETRIES = 3


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def request(url: str, *, token: str | None = None, data=None, method=None,
            content_type="application/octet-stream"):
    headers = {"User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
        headers["Accept"] = "application/vnd.github+json"
    if data is not None:
        headers["Content-Type"] = content_type
    req = Request(url, data=data, headers=headers, method=method)
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            with urlopen(req, timeout=TIMEOUT) as response:
                return response.read(), response.headers
        except (HTTPError, URLError, TimeoutError) as exc:
            last_error = exc
            if isinstance(exc, HTTPError) and exc.code not in (429, 500, 502, 503, 504):
                raise
            if attempt + 1 < MAX_RETRIES:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"Request failed: {url}: {last_error}")


def get_text(url: str) -> str:
    body, _ = request(url)
    return body.decode("utf-8", errors="replace")


def download(url: str, destination: Path) -> dict:
    destination.parent.mkdir(parents=True, exist_ok=True)
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            digest = hashlib.sha256()
            size = 0
            with urlopen(req, timeout=TIMEOUT) as response, destination.open("wb") as out:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
            if size == 0:
                raise RuntimeError(f"Downloaded empty file: {url}")
            return {
                "name": destination.name,
                "url": url,
                "size": size,
                "sha256": digest.hexdigest(),
            }
        except Exception as exc:
            last_error = exc
            destination.unlink(missing_ok=True)
            if attempt + 1 < MAX_RETRIES:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"Download failed: {url}: {last_error}")


def load_metadata() -> dict:
    if METADATA_FILE.exists():
        return json.loads(METADATA_FILE.read_text(encoding="utf-8"))
    return {
        "schema_version": 1,
        "updated_at": None,
        "tor": {"version": None, "release_tag": None, "files": {}},
        "geoip": {"version": None, "release_tag": None, "files": {}},
    }


def github_api(path: str, token: str, *, data=None, method=None):
    url = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}"
    body, _ = request(
        url, token=token,
        data=json.dumps(data).encode() if data is not None else None,
        method=method,
        content_type="application/vnd.github+json",
    )
    return json.loads(body) if body else None


def find_release(tag: str, token: str):
    try:
        return github_api(f"releases/tags/{quote(tag, safe='')}", token)
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def publish_release(tag: str, title: str, body: str, assets: list[Path],token: str) -> str:
    release = find_release(tag, token)
    if release is None:
        release = github_api(
            "releases", token,
            data={"tag_name": tag, "name": title, "body": body,
                  "draft": False, "prerelease": False},
            method="POST",
        )

    existing = {asset["name"] for asset in release.get("assets", [])}
    upload_url = release["upload_url"].split("{", 1)[0]
    for path in assets:
        if path.name in existing:
            continue
        content = path.read_bytes()
        url = f"{upload_url}?name={quote(path.name)}"
        request(url, token=token, data=content, method="POST")
        print(f"Published asset: {path.name}")

    return release["html_url"]


def verify_tor_signature(archive: Path, signature: Path, workdir: Path):
    key_file = workdir / "tor-signing-key.asc"
    download(TOR_SIGNING_KEY, key_file)

    gnupg_home = workdir / "gnupg"
    gnupg_home.mkdir(mode=0o700, exist_ok=True)
    subprocess.run(
        ["gpg", "--homedir", str(gnupg_home), "--batch", "--import", str(key_file)],
        check=True, capture_output=True, text=True,
    )
    result = subprocess.run(
        ["gpg", "--homedir", str(gnupg_home), "--batch", "--status-fd", "1",
         "--verify", str(signature), str(archive)],
        check=True, capture_output=True, text=True,
    )
    valid_fingerprints = []
    for line in result.stdout.splitlines():
        if line.startswith("[GNUPG:] VALIDSIG "):
            fields = line.split()
            # GnuPG reports the signing subkey first and the primary-key
            # fingerprint as the final field when a subkey made the signature.
            valid_fingerprints.extend(
                value.upper() for value in (fields[2], fields[-1]) if len(value) == 40
            )
    if TOR_SIGNING_FINGERPRINT not in valid_fingerprints:
        raise RuntimeError(
            "Tor bundle signature did not validate against the pinned Tor Browser "
            "Developers signing-key fingerprint."
        )


def discover_tor():
    html = get_text(TOR_INDEX)
    parser = Links()
    parser.feed(html)

    # The official index contains both stable and alpha bundles.
    # Accept only stable numeric versions (for example, 16.0.4).
    selected = {}
    for href in parser.hrefs:
        if "tor-expert-bundle-" not in href or not href.endswith(".tar.gz"):
            continue

        url = urljoin(TOR_INDEX, href)
        name = urlparse(url).path.rsplit("/", 1)[-1]
        match = re.fullmatch(
            r"tor-expert-bundle-(windows|linux|macos)-(i686|x86_64|aarch64)-"
            r"(\d+(?:\.\d+)+)\.tar\.gz",
            name,
        )
        if not match:
            continue

        platform, arch, version = match.groups()
        key = f"{platform}-{arch}"
        version_key = tuple(int(part) for part in version.split("."))
        current = selected.get(key)
        if current is None or version_key > current[0]:
            selected[key] = (version_key, version, url, name)

    if not selected:
        raise RuntimeError("Could not parse supported stable Expert Bundle links.")

    versions = {item[1] for item in selected.values()}
    if len(versions) != 1:
        raise RuntimeError(
            f"Official index contains inconsistent bundle versions: {versions}"
        )
    version = versions.pop()

    result = []
    for _, _, url, name in sorted(selected.values()):
        result.append((url, url + ".asc", name))
    return version, result


def update_tor(metadata: dict, token: str, workdir: Path):
    version, downloads = discover_tor()
    tag = f"tor-expert-bundle-{version}"
    existing_release = find_release(tag, token)
    expected_names = {
        name
        for _, _, name in downloads
    } | {
        name + ".asc"
        for _, _, name in downloads
    }
    if (metadata["tor"].get("version") == version and existing_release
            and expected_names.issubset(
                {asset["name"] for asset in existing_release.get("assets", [])}
            )):
        print(f"Tor Expert Bundle {version} is already mirrored.")
        return

    assets = []
    files_info = {}
    for url, sig_url, name in downloads:
        archive = workdir / name
        signature = workdir / (name + ".asc")
        info = download(url, archive)
        download(sig_url, signature)
        verify_tor_signature(archive, signature, workdir)
        assets.extend([archive, signature])
        files_info[name] = {
            **info,
            "signature": name + ".asc",
            "signature_url": sig_url,
            "verified": True,
        }

    release_url = publish_release(
        tag, f"Tor Expert Bundle {version}",
        "Official Tor Project Expert Bundles. Each archive was verified "
        "against the pinned Tor Browser Developers OpenPGP signing key.",
        assets, token,
    )
    metadata["tor"] = {
        "version": version,
        "release_tag": tag,
        "release_url": release_url,
        "source": TOR_INDEX,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "files": files_info,
    }


def discover_geoip():
    html = get_text(GEOIP_INDEX)
    version_match = re.search(r"IPFire database version\s+([A-Za-z0-9T]+)", html)
    if not version_match:
        raise RuntimeError("Could not detect GeoIP database version on official page.")
    version = version_match.group(1)
    parser = Links()
    parser.feed(html)
    links = {}
    for href in parser.hrefs:
        name = href.rstrip("/").rsplit("/", 1)[-1]
        if name in ("geoip", "geoip6"):
            links[name] = urljoin(GEOIP_INDEX, href)
    if set(links) != {"geoip", "geoip6"}:
        raise RuntimeError("Official GeoIP page did not expose both geoip and geoip6.")
    return version, links


def update_geoip(metadata: dict, token: str, workdir: Path):
    version, links = discover_geoip()
    tag = f"geoip-{version}"
    existing_release = find_release(tag, token)
    if (metadata["geoip"].get("version") == version and existing_release
            and {"geoip", "geoip6"}.issubset(
                {asset["name"] for asset in existing_release.get("assets", [])}
            )):
        print(f"GeoIP database {version} is already mirrored.")
        return

    assets = []
    files_info = {}
    for name, url in links.items():
        path = workdir / name
        info = download(url, path)
        assets.append(path)
        files_info[name] = info

    release_url = publish_release(
        tag, f"Tor GeoIP {version}",
        "Official Tor Project GeoIP and GeoIP6 database files.",
        assets, token,
    )
    metadata["geoip"] = {
        "version": version,
        "release_tag": tag,
        "release_url": release_url,
        "source": GEOIP_INDEX,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "files": files_info,
    }



def update_readme(metadata: dict):
    readme_file = ROOT / "README.md"
    content = readme_file.read_text(encoding="utf-8")

    tor = metadata.get("tor", {})
    geoip = metadata.get("geoip", {})
    tor_version = tor.get("version") or "Not available"
    geoip_version = geoip.get("version") or "Not available"
    tor_url = tor.get("release_url") or "https://github.com/abbas-bachari/TorMirror/releases"
    geoip_url = geoip.get("release_url") or "https://github.com/abbas-bachari/TorMirror/releases"
    updated_at = metadata.get("updated_at") or "Not available"
    updated_at_display = metadata.get("updated_at_display") or updated_at

    status = f"""<!-- MIRROR_STATUS_START -->
## Latest mirror status

| Component | Mirrored version | Release |
|:--|:--:|:--|
| **Tor Expert Bundle** | `{tor_version}` | [Download / Assets]({tor_url}) |
| **GeoIP + GeoIP6** | `{geoip_version}` | [Download / Assets]({geoip_url}) |

<div align="center">

_Last successful synchronization (UTC):_ **{updated_at_display}**

</div>
<!-- MIRROR_STATUS_END -->"""

    pattern = r"<!-- MIRROR_STATUS_START -->.*?<!-- MIRROR_STATUS_END -->"
    updated_content, count = re.subn(
        pattern, lambda _: status, content, count=1, flags=re.DOTALL
    )
    if count != 1:
        raise RuntimeError("README status markers were not found exactly once.")

    readme_file.write_text(updated_content, encoding="utf-8")


def main():
    token = os.environ.get("GITHUB_TOKEN")
    repository = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repository:
        raise RuntimeError("GITHUB_TOKEN and GITHUB_REPOSITORY are required.")

    metadata = load_metadata()
    with tempfile.TemporaryDirectory(prefix="tormirror-") as temp:
        workdir = Path(temp)
        update_tor(metadata, token, workdir)
        update_geoip(metadata, token, workdir)

    metadata["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    metadata["updated_at_display"] = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    METADATA_FILE.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    update_readme(metadata)
    print("TorMirror update completed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
