"""Check published Google ADK wheels without installing or importing ADK."""

import argparse
import hashlib
import io
import json
import subprocess
import sys
from email.parser import BytesParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.version import Version

INDEX = "https://pypi.org/pypi/google-adk/json"
FIRST_RELEASE = Version("2.10.0")
MODULE = "google/adk/integrations/mongodb/"
PYMONGO = SpecifierSet(">=4.9,<5")


def releases(index, requested=None):
    """Revisit every eligible version, including multiple releases on one day."""
    for version in sorted(index, key=Version):
        if Version(version) < FIRST_RELEASE or (requested and requested != version):
            continue
        files = [item for item in index[version] if not item["yanked"]]
        if files:
            yield version, files


def check_metadata(metadata, version):
    if metadata["Name"] != "google-adk" or metadata["Version"] != version:
        raise ValueError("wheel name or version does not match the release")
    if "mongodb" not in metadata.get_all("Provides-Extra", []):
        raise ValueError("missing mongodb extra")
    for entry in metadata.get_all("Requires-Dist", []):
        dep = Requirement(entry)
        if (
            dep.name.lower() == "pymongo"
            and dep.marker
            and dep.marker.evaluate({"extra": "mongodb"})
            and not dep.marker.evaluate({"extra": ""})
            and dep.specifier == PYMONGO
        ):
            return
    raise ValueError(f"expected pymongo{PYMONGO} for the mongodb extra")


def check_wheel(data, digest, version):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("wheel SHA-256 does not match PyPI")
    with ZipFile(io.BytesIO(data)) as wheel, TemporaryDirectory() as directory:
        metadata = wheel.read(f"google_adk-{version}.dist-info/METADATA")
        check_metadata(BytesParser().parsebytes(metadata), version)
        sources = [
            name
            for name in wheel.namelist()
            if name.startswith(MODULE) and name.endswith(".py")
        ]
        if MODULE + "__init__.py" not in sources or len(sources) < 2:
            raise ValueError(f"missing MongoDB implementation in {MODULE}")
        # Only copy Python sources and never trust archive paths on disk.
        for number, name in enumerate(sources):
            path = Path(directory) / str(number) / Path(name).name
            path.parent.mkdir()
            path.write_bytes(wheel.read(name))
        result = subprocess.run(
            [
                "ruff",
                "check",
                "--isolated",
                "--no-cache",
                "--target-version",
                "py311",
                "--select",
                "E9,F63,F7,F82",
                "--output-format",
                "concise",
                directory,
            ],
            stdout=subprocess.PIPE,
            text=True,
        )
        if result.returncode:
            raise ValueError(f"Ruff failed: {result.stdout.strip()}")


def check_release(version, files):
    wheels = [item for item in files if item["packagetype"] == "bdist_wheel"]
    if not wheels:
        raise ValueError("no published wheel")
    for item in wheels:
        print(f"Checking {item['filename']}")
        with urlopen(item["url"], timeout=60) as response:
            check_wheel(response.read(), item["digests"]["sha256"], version)
    check_dependencies(version)


def check_dependencies(version):
    # Resolve for the Ubuntu 22.04 worker even when the caller is on macOS.
    result = subprocess.run(
        [
            "uv",
            "pip",
            "compile",
            "--python-version",
            "3.11",
            "--no-build",
            "--python-platform",
            "x86_64-manylinux_2_35",
            "--no-header",
            "--no-annotate",
            "-",
        ],
        input=f"google-adk[mongodb]=={version}\n",
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    for line in result.stdout.splitlines():
        if line.startswith("pymongo==") and line.removeprefix("pymongo==") in PYMONGO:
            print(f"Resolved {line}")
            return
    raise ValueError(f"dependency resolution did not select pymongo{PYMONGO}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="check only this published ADK version")
    args = parser.parse_args()
    with urlopen(INDEX, timeout=30) as response:
        selected = list(releases(json.load(response)["releases"], args.version))
    if not selected:
        parser.error("no matching non-yanked Google ADK releases")

    failures = []
    for version, files in selected:
        try:
            check_release(version, files)
        except (
            OSError,
            ValueError,
            KeyError,
            BadZipFile,
            subprocess.CalledProcessError,
        ) as exc:
            print(f"FAIL google-adk {version}: {exc}", file=sys.stderr)
            failures.append(version)
        else:
            print(f"PASS google-adk {version}")
    print(f"Checked {len(selected)} releases. Failed: {', '.join(failures) or 'none'}")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
