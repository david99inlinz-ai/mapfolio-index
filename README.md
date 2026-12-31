# Mapfolio Index

Build a JSON inventory of Forge metadata in a local directory. Mapfolio discovers a map by its top-level schema, even when a serializer places that field after thousands of bytes of layers or other metadata. Its output keeps the `forge.asset_index.v1` structure, including masters, sets, effects, plates, maps and warnings.

## Quick start

Use Python 3.10 or later. From the project directory, run the bundled metadata example with the standard library alone.

```sh
python -m mapfolio_index scan examples
```

The JSON on stdout contains one map, `shelf.json`, with the name `sample-shelf` and world dimensions 8 by 4. The example contains only fields used by the indexer. Replace `examples` with the root of your asset collection.

To install the console command into a Python environment, run `python -m pip install .`. Installation uses setuptools. The installed program has no third-party runtime dependencies.

```sh
mapfolio-index scan ./assets --output ./catalog/index.json
mapfolio-index scan ./assets --strict --max-map-bytes 33554432
```

The default output is a single JSON line. The optional output file contains the same data formatted as UTF-8 JSON. Its parent directories are created as needed, and an existing file is preserved. Entries use sorted traversal and root-relative POSIX paths. The top-level `root` is absolute and `createdAt` reflects the scan time.

## What changed

The original detector reads 4,096 bytes and searches them for a literal map schema prefix. Its own valid v2 contract fixture begins with the schema. Rewriting that fixture with Python 3.11's `json.dumps(obj, sort_keys=True, separators=(",", ":"))` moves the schema value from byte offset 15 to 6,280. The source indexer then omits the map with a successful exit and an empty warnings list. Catalog consumers see one fewer map even though the data has the same meaning.

Mapfolio reads eligible JSON documents within a byte limit, decodes UTF-8 (including an optional BOM), and compares the decoded top-level `schema` against the exact v1 and v2 identifiers. A nested marker, an unrelated string or an unsupported version does not produce an entry. Each valid map is parsed once.

The default limit is 16 MiB per map candidate, including unrelated JSON with a non-reserved filename. Oversized or unreadable candidates produce path-specific warnings. Ordinary valid JSON with an unrelated schema is ignored. Full parsing can cost more time and memory in directories containing many unrelated JSON files. The byte limit applies to input bytes, not total process memory, and does not apply to reserved metadata files.

## Scan contract

- `master.json`, `set_plan.json`, `fx.json` and `plate.json` use their upstream entry builders. Set entries include take, acceptance and package metadata when available.
- Other lowercase `*.json` files are map candidates, apart from the reserved `set_state.json`. A directory containing a reserved primary document is a leaf. Hidden directories, dependency directories and upstream staging names are skipped according to the upstream walk rules.
- Warnings are included in the index. Normal successful scans exit 0. `--strict` emits the same index and exits 3 if any warning was recorded. Runtime failures exit 1 and CLI usage errors exit 2.
- The scanner indexes declarations and selected metadata. Full bundle validation, media decoding and asset generation are outside its scope. Use a trusted local project tree. Explicit output creation is optional.

## Regression tests

```sh
python -m unittest discover -s tests -v
```

The tests create synthetic temporary directories to exercise both map versions with early and late schema fields, nested lookalikes, Unicode escapes and BOMs, the byte-limit boundary, malformed JSON, the existing asset categories, CLI exit codes and exclusive output creation.

## Origin and license

Mapfolio Index is an independent derivative of 0x0funky's Agent Sprite Forge indexer, pinned to commit `b04eff2879d7197150dc0cc62ced638d3f0ddeb8` (upstream tool version 1.2.1). The entry builders, traversal and set-lock handling are adapted from that source. Mapfolio supplies the map reader, diagnostics, package entry point and regression tests. The MIT license and original copyright notice accompany the source.

- [Upstream indexer at the pinned revision](https://github.com/0x0funky/agent-sprite-forge/blob/b04eff2879d7197150dc0cc62ced638d3f0ddeb8/shared/forge_index.py)
- [Original detector and scan code](https://github.com/0x0funky/agent-sprite-forge/blob/b04eff2879d7197150dc0cc62ced638d3f0ddeb8/shared/forge_index.py#L401-L455)
- [Upstream contract fixture](https://github.com/0x0funky/agent-sprite-forge/blob/b04eff2879d7197150dc0cc62ced638d3f0ddeb8/tests/fixtures/contracts/map.map_bundle_v2.valid-layout-build.json)
- [Upstream MIT license](https://github.com/0x0funky/agent-sprite-forge/blob/b04eff2879d7197150dc0cc62ced638d3f0ddeb8/LICENSE) and [included license](LICENSE)
