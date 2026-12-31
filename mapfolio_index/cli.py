import argparse
import json
import sys
from pathlib import Path

from .core import MAX_MAP_BYTES, scan


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="mapfolio-index", description="Catalog local Forge asset metadata as JSON."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    scan_parser = commands.add_parser("scan", help="scan a directory for Forge metadata")
    scan_parser.add_argument("directory", type=Path)
    scan_parser.add_argument("--output", type=Path, help="also write the index to a new UTF-8 file")
    scan_parser.add_argument("--strict", action="store_true", help="exit 3 after reporting scan warnings")
    scan_parser.add_argument("--max-map-bytes", type=int, default=MAX_MAP_BYTES,
                             help="byte limit per map candidate (default: %(default)s)")
    args = parser.parse_args(argv)
    if not 1 <= args.max_map_bytes < sys.maxsize:
        parser.error("--max-map-bytes must be a positive supported byte count")
    try:
        index = scan(args.directory, max_map_bytes=args.max_map_bytes)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(index, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
        print(json.dumps(index, ensure_ascii=True))
    except FileExistsError:
        print("error: output already exists", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 3 if args.strict and index["warnings"] else 0
