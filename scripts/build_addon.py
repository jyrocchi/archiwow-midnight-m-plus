from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from validate_project import ROOT


def main():
    addon = ROOT / "addon" / "APWoW"
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    path = dist / "APWoW.zip"
    with ZipFile(path, "w") as archive:
        for filename in ("APWoW.lua", "APWoW.toc", "Media/Jyrodoro.tga"):
            entry = ZipInfo(f"APWoW/{filename}", date_time=(1980, 1, 1, 0, 0, 0))
            archive.writestr(entry, (addon / filename).read_bytes(), compress_type=ZIP_DEFLATED)
    print(f"Built {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
