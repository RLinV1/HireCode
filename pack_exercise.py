"""Build an importable interview exercise from selected files in an existing repo."""

import argparse
import json
from pathlib import Path

from server import MAX_BODY, normalize


def pack(root, paths, readme, entry, title, language, summary, kind):
    root = root.resolve(strict=True)
    files = {}
    for name in dict.fromkeys([readme, entry, *paths]):
        path = Path(name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Choose a relative path under the repository: {name}")
        resolved = (root / path).resolve(strict=True)
        if not resolved.is_relative_to(root) or not resolved.is_file():
            raise ValueError(f"Choose a file inside the repository: {name}")
        if resolved.stat().st_size > 256 * 1024:
            raise ValueError(f"File exceeds 256 KiB: {name}")
        files[path.as_posix()] = resolved.read_text(encoding="utf-8")
    package = normalize({"title": title, "language": language, "summary": summary, "kind": kind,
                         "entry": Path(entry).as_posix(), "readme": files[Path(readme).as_posix()],
                         "steps": [], "files": files})
    raw = json.dumps(package, indent=2, ensure_ascii=False).encode("utf-8")
    if len(raw) > MAX_BODY:
        raise ValueError("The package exceeds the 2 MiB upload limit.")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--language", required=True)
    parser.add_argument("--summary", required=True)
    parser.add_argument("--kind", default="Practice")
    parser.add_argument("--entry", required=True, help="First file the candidate should open")
    parser.add_argument("--readme", default="README.md")
    parser.add_argument("--file", action="append", default=[], help="Additional candidate-visible file (repeatable)")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        raw = pack(args.repository, args.file, args.readme, args.entry, args.title, args.language,
                   args.summary, args.kind)
        with args.output.open("xb") as output:
            output.write(raw)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Could not create exercise: {exc}\n")
    print(f"Created {args.output} ({len(raw):,} bytes). Review the package before sharing.")


if __name__ == "__main__":
    main()
