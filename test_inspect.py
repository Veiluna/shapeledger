"""Incremental baseline inspection contract, written before implementation."""

import json
import tempfile
import unittest
from pathlib import Path
import shapeledger as s


class InspectionTests(unittest.TestCase):
    def test_all_views_are_value_free_deterministic_and_empty_safe(self):
        profile = s.profile_values(
            [
                {"a": None, "obj": {"x": 1}, "items": []},
                {"a": "SECRET_VALUE", "obj": {}, "items": [True]},
            ]
        )
        payload = s.export_profile(profile, "synthetic")
        for view in s.INSPECT_VIEWS:
            first = s.inspect_baseline(payload, view, path="$/k:a")
            self.assertEqual(first, s.inspect_baseline(payload, view, path="$/k:a"))
            self.assertNotIn("SECRET_VALUE", json.dumps(first))
            self.assertIn("scope", first)
            self.assertEqual(first["sampling"]["truncated"], False)
            self.assertIsInstance(first["items"], list)
            self.assertIsInstance(
                s.inspect_baseline(
                    s.export_profile(s.profile_values([]), "empty"), view
                )["items"],
                list,
            )

    def test_positive_negative_and_unknown(self):
        payload = s.export_profile(
            s.profile_values([{"a": None, "x": 1}, {"x": "text"}]), "synthetic"
        )
        view = lambda name, **kw: s.inspect_baseline(payload, name, **kw)["items"]
        if "missing" in s.INSPECT_VIEWS:
            self.assertEqual(view("missing")[0]["path"], "$/k:a")
        if "multitype" in s.INSPECT_VIEWS:
            self.assertEqual(view("multitype")[0]["path"], "$/k:x")
        if "null-only" in s.INSPECT_VIEWS:
            self.assertEqual(view("null-only")[0]["path"], "$/k:a")
        if "types" in s.INSPECT_VIEWS:
            self.assertEqual(
                next(r for r in view("types") if r["path"] == "$/k:x")["counts"],
                {"number": 1, "string": 1},
            )
        if "nulls" in s.INSPECT_VIEWS:
            self.assertEqual(view("nulls")[0]["nulls"], 1)
        if "complete" in s.INSPECT_VIEWS:
            self.assertEqual([r["path"] for r in view("complete")], ["$/k:x"])
        if "optional" in s.INSPECT_VIEWS:
            self.assertEqual(view("optional")[0]["missing"], 1)
        if "opportunities" in s.INSPECT_VIEWS:
            self.assertIsNone(view("opportunities")[0]["parent_objects"])
        if "low-sample" in s.INSPECT_VIEWS:
            self.assertEqual(view("low-sample", min_observations=1), [])
        if "depths" in s.INSPECT_VIEWS:
            self.assertEqual(
                view("depths"), [{"depth": 0, "paths": 1}, {"depth": 1, "paths": 2}]
            )
        if "deepest" in s.INSPECT_VIEWS:
            self.assertTrue(all(r["depth"] == 1 for r in view("deepest")))
        if "children" in s.INSPECT_VIEWS:
            self.assertEqual(view("children")[0]["children"], ["$/k:a", "$/k:x"])
        if "empty-arrays" in s.INSPECT_VIEWS:
            self.assertEqual(view("empty-arrays"), [])
        if "elements" in s.INSPECT_VIEWS:
            self.assertEqual(view("elements"), [])
        if "exact" in s.INSPECT_VIEWS:
            self.assertEqual(view("exact", path="$/k:a")[0]["path"], "$/k:a")
            self.assertEqual(view("exact", path="$/k:absent"), [])
        if "coverage" in s.INSPECT_VIEWS:
            empty = s.export_profile(s.profile_values([]), "empty")
            self.assertIsNone(
                s.inspect_baseline(empty, "coverage")["items"][0]["complete_fraction"]
            )
        with self.assertRaises(ValueError):
            s.inspect_baseline(payload, "unknown")

    def test_truncation_and_legacy_unknown_stay_visible_in_all_views(self):
        payload = s.export_profile(s.profile_values([{"items": []}]), "synthetic")
        payload["profile"]["truncated"] = True
        payload["profile"]["max_samples"] = 1
        for view in s.INSPECT_VIEWS:
            result = s.inspect_baseline(payload, view)
            self.assertTrue(result["sampling"]["truncated"])
            self.assertEqual(result["sampling"]["max_samples"], 1)
        if "elements" in s.INSPECT_VIEWS:
            self.assertIsNone(
                s.inspect_baseline(payload, "elements")["items"][0]["element_types"]
            )
        payload["schema"] = "shapeledger.profile/1"
        del payload["profile"]["truncated"], payload["profile"]["max_samples"]
        for view in s.INSPECT_VIEWS:
            self.assertIsNone(
                s.inspect_baseline(payload, view)["sampling"]["truncated"]
            )

    def test_cli_inspect_validates_baseline_and_preserves_metadata(self):
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as folder:
            baseline = Path(folder) / "baseline.json"
            payload = s.export_profile(s.profile_values([{"a": 1}]), "demo")
            baseline.write_text(json.dumps(payload), encoding="utf-8")
            cmd = [
                sys.executable,
                "-B",
                str(Path(s.__file__).resolve()),
                "inspect",
                str(baseline),
                "--expect-label",
                "demo",
            ]
            good = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertEqual(
                json.loads(good.stdout)["source"]["shards"], payload["shards"]
            )
            bad = subprocess.run(cmd[:-1] + ["wrong"], capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2)

    def test_single_file_demo_in_empty_directory_and_coverage_exits(self):
        import subprocess
        import sys
        import shutil

        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "shapeledger.py"
            shutil.copyfile(s.__file__, target)
            command = [sys.executable, "-B", str(target), "inspect", "--demo"]
            result = subprocess.run(command, cwd=folder, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["sampling"]["samples"], 3)
            self.assertEqual(
                sorted(p.name for p in Path(folder).iterdir()), ["shapeledger.py"]
            )
            if "coverage" in s.INSPECT_VIEWS:
                for threshold, code in [("0", 0), ("1", 1)]:
                    result = subprocess.run(
                        command
                        + ["--view", "coverage", "--min-complete-fraction", threshold],
                        cwd=folder,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, code, result.stderr)
                result = subprocess.run(
                    command + ["--min-complete-fraction", "0.5"],
                    cwd=folder,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
