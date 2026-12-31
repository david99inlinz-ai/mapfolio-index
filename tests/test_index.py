import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from mapfolio_index import scan
from mapfolio_index.core import MAP_SCHEMAS


class IndexTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.folder = Path(workspace.name) / "input"
        self.folder.mkdir()

    def write(self, relative, value, **options):
        path = self.folder / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, **options), encoding="utf-8")
        return path

    def cli(self, *options):
        return subprocess.run(
            [sys.executable, "-B", "-m", "mapfolio_index", "scan", str(self.folder), *options],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )

    def test_key_order_and_both_versions(self):
        for version in MAP_SCHEMAS:
            document = {"schema": version, "id": "sample", "layers": [{"name": "floor"}] * 400}
            with self.subTest(version=version):
                first = self.write("unsorted.json", document)
                late = self.write("sorted.json", document, sort_keys=True)
                self.assertLess(first.read_bytes().index(version.encode()), 4096)
                self.assertGreater(late.read_bytes().index(version.encode()), 4096)
                index = scan(self.folder)
                self.assertEqual(index["warnings"], [])
                self.assertEqual([m["path"] for m in index["maps"]], ["sorted.json", "unsorted.json"])
                a, b = index["maps"]
                for key in ("name", "layers", "objects", "schemaVersion", "world"):
                    self.assertEqual(a[key], b[key])

    def test_excludes_non_maps(self):
        self.write("nested.json", {"data": {"schema": MAP_SCHEMAS[0]}})
        self.write("array.json", [{"schema": MAP_SCHEMAS[1]}])
        self.write("unknown.json", {"schema": "generate2dmap.map_bundle.v10"})
        self.write("irrelevant.json", {"schema": ["irrelevant"]})
        index = scan(self.folder)
        self.assertEqual((index["maps"], index["warnings"]), ([], []))

    def test_bom_and_unicode_escape(self):
        payload = b'\xef\xbb\xbf{"schema": "generate2dmap.map_bundle.\\u00762", "id": "test"}'
        (self.folder / "encoded.json").write_bytes(payload)
        self.assertEqual(scan(self.folder)["maps"][0]["schemaVersion"], MAP_SCHEMAS[1])

    def test_limit_and_warning_exit(self):
        path = self.write("large.json", {"schema": MAP_SCHEMAS[1], "layers": ["wide"] * 200})
        boundary = path.stat().st_size
        self.assertEqual(len(scan(self.folder, max_map_bytes=boundary)["maps"]), 1)
        run = self.cli("--strict", "--max-map-bytes", str(boundary - 1))
        self.assertEqual(run.returncode, 3, run.stderr)
        index = json.loads(run.stdout)
        self.assertEqual(index["maps"], [])
        self.assertIn("large.json", index["warnings"][0])

    def test_invalid_json_warns_and_scan_continues(self):
        (self.folder / "broken.json").write_text("{", encoding="utf-8")
        self.write("valid.json", {"schema": MAP_SCHEMAS[0]})
        run = self.cli()
        self.assertEqual(run.returncode, 0, run.stderr)
        out = json.loads(run.stdout)
        self.assertEqual(len(out["maps"]), 1)
        self.assertIn("broken.json", out["warnings"][0])

    def test_legacy_categories_and_traversal(self):
        self.write("a/master.json", {"schema": "generate2dsprite.master.v1"})
        self.write("b/set_plan.json", {"schema": "video2dsprite.sprite_set_plan.v1"})
        self.write("c/fx.json", {"schema": "generate2dsprite.pixelfx.v1"})
        self.write("d/plate.json", {"schema": "generate2dmap.hibit_plate.v1"})
        for path in ("a/nested/map.json", ".hidden/map.json", "node_modules/map.json"):
            self.write(path, {"schema": MAP_SCHEMAS[1]})
        out = scan(self.folder)
        for key in ("masters", "sets", "fx", "plates"):
            self.assertEqual(len(out[key]), 1, key)
        self.assertEqual((out["maps"], out["warnings"]), ([], []))

    def test_no_clobber_and_cli_errors(self):
        self.write("atlas.json", {"schema": MAP_SCHEMAS[1]})
        target = self.folder.parent / "new.json"
        run = self.cli("--output", str(target))
        self.assertEqual(run.returncode, 0, run.stderr)
        data = target.read_bytes()
        self.assertEqual(json.loads(run.stdout), json.loads(data))
        self.assertEqual(self.cli("--output", str(target)).returncode, 1)
        self.assertEqual(target.read_bytes(), data)
        self.assertEqual(self.cli("--max-map-bytes", "0").returncode, 2)
