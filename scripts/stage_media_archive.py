"""Stage a SHA-256-verified local backup for Cloudflare Pages."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory


def stage(source: Path, output: Path) -> None:
    catalog = Path(__file__).resolve().parents[1] / "catalog"
    receipt = (catalog / "legacy-media.json").read_bytes()
    manifest = json.loads(receipt)
    entries = {}
    for line in (catalog / "archive.sha256").read_text().splitlines():
        digest, key = line.split("  ", 1)
        if (
            not re.fullmatch(r"[0-9a-f]{64}", digest)
            or not re.fullmatch(r"(?:media|originals)/[\w./-]+", key, re.ASCII)
            or any(part in ("", ".", "..") for part in key.split("/"))
            or key in entries
        ):
            raise ValueError(f"Invalid manifest entry: {key}")
        entries[key] = digest

    if (
        len(entries) != manifest["objects"]
        or sha256("\n".join(sorted(entries)).encode()).hexdigest() != manifest["keysSha256"]
    ):
        raise ValueError("Archive manifest differs from the gallery catalog")
    if len(entries) + 3 > 20_000:
        raise ValueError("Archive exceeds the Pages Free file limit")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)

    with TemporaryDirectory(prefix=".gallery-archive-", dir=output.parent) as temporary:
        directory = Path(temporary) / "archive"
        for key, digest in entries.items():
            media = source / key
            if media.stat().st_size > 25 * 1024**2:
                raise ValueError(f"Pages file size limit exceeded: {key}")
            contents = media.read_bytes()
            if sha256(contents).hexdigest() != digest:
                raise ValueError(f"SHA-256 mismatch: {key}")
            target = directory / key
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(contents)

        migration = directory / "migration"
        migration.mkdir()
        (migration / "legacy-v1.json").write_bytes(receipt)
        (directory / "_headers").write_text(
            "/media/*\n  Cache-Control: public, max-age=604800\n"
            "/originals/*\n  Content-Disposition: attachment\n"
            "  Cache-Control: public, max-age=604800\n"
        )
        (directory / "404.html").write_text("<!doctype html><title>404</title>File not found.\n")
        shutil.move(directory, output)

    print(f"Verified and staged {len(entries)} media files at {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    stage(args.source, args.output)
