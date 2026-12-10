import subprocess
import sys
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from generate_catalog import write_data
from validate_project import ROOT, SRC, WORLD_PACKAGE, ensure, validate_catalogs, validate_structure


def pack_world(destination):
    with ZipFile(destination, "w") as archive:
        for path in sorted(SRC.rglob("*")):
            relative = path.relative_to(SRC)
            if path.is_file() and not any(part.startswith(".") or part == "__pycache__" for part in relative.parts):
                member = ZipInfo(f"{WORLD_PACKAGE}/{relative.as_posix()}", date_time=(1980, 1, 1, 0, 0, 0))
                archive.writestr(member, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
        archive.writestr(
            ZipInfo(f"{WORLD_PACKAGE}/LICENSE", date_time=(1980, 1, 1, 0, 0, 0)),
            (ROOT / "LICENSE").read_bytes(),
        )
    with ZipFile(destination) as archive:
        ensure(archive.testzip() is None, "APWorld archive failed its CRC check.")
        roots = {PurePosixPath(name).parts[0] for name in archive.namelist()}
        ensure(roots == {WORLD_PACKAGE}, "APWorld must have exactly one matching package directory.")
        ensure(f"{WORLD_PACKAGE}/__init__.py" in archive.namelist(), "APWorld package has no __init__.py.")


def main():
    validate_catalogs()
    write_data()
    validate_structure()
    subprocess.run([sys.executable, "-m", "pytest"], cwd=ROOT, check=True)
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=dist) as staging:
        destination = dist / f"{WORLD_PACKAGE}.apworld"
        candidate = Path(staging) / destination.name
        pack_world(candidate)
        candidate.replace(destination)
    print(f"Built {destination.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
