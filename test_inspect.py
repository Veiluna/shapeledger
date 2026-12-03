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
        if "sparsity" in s.INSPECT_VIEWS:
            sparse = next(r for r in view("sparsity") if r["bucket"] == "sparse")
            self.assertEqual(sparse["upper"], 1)
            self.assertTrue(sparse["upper_inclusive"])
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

    def test_saved_baseline_cli_sparsity_uses_exact_integer_counts(self):
        if "sparsity" not in s.INSPECT_VIEWS:
            return
        import subprocess
        import sys

        parents = 10**20
        cases = [
            (0, "dense"),
            (parents // 10 - 1, "dense"),
            (parents // 10, "partial"),
            (parents // 10 + 1, "partial"),
            (parents // 2 - 1, "partial"),
            (parents // 2, "sparse"),
            (parents // 2 + 1, "sparse"),
            (parents - 1, "sparse"),
        ]
        payload = s.export_profile(s.profile_values([{"a": 1}]), "large")
        profile = payload["profile"]
        profile["samples"] = parents
        profile["nodes"]["$"].update(observations=parents, types={"object": parents})
        field = profile["nodes"]["$/k:a"]
        with tempfile.TemporaryDirectory() as folder:
            baseline = Path(folder) / "baseline.json"
            command = [
                sys.executable,
                "-B",
                str(Path(s.__file__).resolve()),
                "inspect",
                str(baseline),
                "--expect-label",
                "large",
                "--view",
                "sparsity",
            ]
            for missing, expected in cases:
                with self.subTest(missing=missing):
                    observed = parents - missing
                    field.update(
                        observations=observed,
                        types={"number": observed},
                        parent_objects=parents,
                        missing=missing,
                        presence=observed / parents,
                    )
                    baseline.write_text(json.dumps(payload), encoding="utf-8")
                    result = subprocess.run(command, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    items = json.loads(result.stdout)["items"]
                    counts = {item["bucket"]: item["paths"] for item in items}
                    expected_counts = {
                        "dense": 0,
                        "partial": 0,
                        "sparse": 0,
                        "unknown": 1,
                    }
                    expected_counts[expected] = 1
                    self.assertEqual(counts, expected_counts)

    def test_extreme_small_coverage_gate_is_bounded_and_exact(self):
        if "coverage" not in s.INSPECT_VIEWS:
            return
        from decimal import Decimal

        self.assertTrue(s.coverage_passed(1, 3, Decimal("1e-1000000000")))
        self.assertFalse(s.coverage_passed(0, 1, Decimal("1e-1000000000")))
        self.assertTrue(s.coverage_passed(0, 1, Decimal("0")))
        self.assertFalse(s.coverage_passed(0, 0, Decimal("0")))
        self.assertFalse(
            s.coverage_passed(2, 3, Decimal("0.6666666666666666666666666667"))
        )
        self.assertTrue(
            s.coverage_passed(2, 3, Decimal("0.6666666666666666666666666666"))
        )


if __name__ == "__main__":
    unittest.main()
