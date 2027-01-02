import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build
from build import build_fingerprint, read_version


class VersionTests(unittest.TestCase):
    def test_version_is_release_tag_compatible(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(version, re.compile(r"\A\d+\.\d+(?:\.\d+)?\Z"))

    def test_beta_build_version_is_accepted(self):
        with patch.dict("os.environ", {"GETS_BUILD_VERSION": "0.8-beta.feat-example.42"}):
            self.assertEqual(read_version(), "0.8-beta.feat-example.42")

    def test_nml_compiler_is_available(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "nmlc"), "--version"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertTrue(result.stdout.startswith("0.9.0"), result.stdout)


class BuildFingerprintTests(unittest.TestCase):
    def test_fingerprint_reuses_unchanged_files_and_detects_changes(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            source = temp_root / "input.dat"
            source.write_bytes(b"initial")

            with patch("build.ROOT", temp_root), patch("build.BUILD_INPUTS", ("input.dat",)):
                original_fingerprint, file_states = build_fingerprint({})
                unchanged_fingerprint, unchanged_states = build_fingerprint(file_states)
                self.assertEqual(original_fingerprint, unchanged_fingerprint)
                self.assertEqual(file_states, unchanged_states)

                source.write_bytes(b"changed content")
                changed_fingerprint, _ = build_fingerprint(unchanged_states)
                self.assertNotEqual(original_fingerprint, changed_fingerprint)

    def test_ci_build_cache_restores_versioned_output_without_compiling(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            build_dir = temp_root / "build"
            build_dir.mkdir()
            (temp_root / "VERSION").write_text("0.8\n", encoding="utf-8")
            (build_dir / "GETS2.nml").write_text("compiled source", encoding="utf-8")
            (build_dir / "GETS2.grf").write_bytes(b"cached grf")
            (build_dir / "GETS2.build.json").write_text("{}", encoding="utf-8")

            with (
                patch("build.ROOT", temp_root),
                patch("build.VERSION_FILE", temp_root / "VERSION"),
                patch.dict(
                    "os.environ",
                    {
                        "GETS_BUILD_CACHE_HIT": "true",
                        "GETS_BUILD_VERSION": "0.8-beta.test.1",
                    },
                ),
                patch(
                    "build.build_fingerprint",
                    side_effect=AssertionError("fingerprint should be skipped"),
                ),
                patch("build.subprocess.run", side_effect=AssertionError("compiler should be skipped")),
            ):
                self.assertEqual(build.main(), 0)

            self.assertEqual((build_dir / "gets0.8-beta.test.1.grf").read_bytes(), b"cached grf")


class DvtCoverageTests(unittest.TestCase):
    def test_legacy_dvt_locomotives_follow_wagon_speed_option(self):
        expected_limits = {
            "DOBUE_DVT_LOCO.pnml": 90,
            "YL_DVT_LOCO.pnml": 120,
            "HASENKASTEN_LOCO.pnml": 120,
            "DOSTO_1GEN_DVT_LOCO.pnml": 140,
            "KARLSRUHER_LOCO.pnml": 140,
            "Modus_DVT_LOCO.pnml": 160,
            "DOSTO_2GEN_DVT_LOCO.pnml": 160,
            "IC2_DVT_LOCO.pnml": 160,
            "X_Wagen_DVT_LOCO.pnml": 140,
        }
        passenger = ROOT / "src" / "PASSENGER"
        for filename, limit in expected_limits.items():
            with self.subTest(filename=filename):
                source = (passenger / filename).read_text(encoding="utf-8")
                self.assertIn(f"wagon_speed_limits ? {limit} : 999", source)
                self.assertIn("version_openttd(16, 0)", source)
                self.assertIn("disable_item(FEAT_TRAINS", source)

    def test_bc6s_becomes_an_unpowered_cab_wagon_in_openttd_16(self):
        source = (ROOT / "src" / "PASSENGER" / "BC6S.pnml").read_text(encoding="utf-8")
        self.assertEqual(source.count("? 0 : 1) hp"), 4)
        self.assertEqual(source.count("? 4 : 0)"), 4)

    def test_dvt_wagon_families_have_hascab(self):
        expected = {
            "DOBUE_DVT.pnml": 2,
            "YL_DVT.pnml": 4,
            "HASENKASTEN.pnml": 8,
            "DOSTO_1GEN_DVT.pnml": 4,
            "KARLSRUHER.pnml": 10,
            "Modus_DVT.pnml": 1,
            "DOSTO_2GEN_DVT.pnml": 4,
            "IC2.pnml": 1,
            "X_Wagen_DVT.pnml": 7,
            "NWagen_480.pnml": 6,
        }
        passenger = ROOT / "src" / "PASSENGER"
        for filename, count in expected.items():
            with self.subTest(filename=filename):
                source = (passenger / filename).read_text(encoding="utf-8")
                self.assertGreaterEqual(source.count(", 4);"), count)


if __name__ == "__main__":
    unittest.main()
