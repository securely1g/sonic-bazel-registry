import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p4_obs_sources import ORIGIN, sources, stage


class SourceInputsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.digest = hashlib.sha256(b"test input").hexdigest()

    def module(self, name, primary, recipe):
        entry = self.root / "modules" / name / "1"
        entry.mkdir(parents=True)
        (entry / "source.json").write_text(json.dumps({
            "url": primary, "integrity": "sha256-" + base64.b64encode(bytes.fromhex(self.digest)).decode()
        }))
        (entry / "MODULE.bazel").write_text(recipe)
        return entry

    def test_module_and_dependency_archives(self):
        pi = "p4lang-pi_0.1.3.orig.tar.gz"
        deb = "p4lang-pi_0.1.3-2.debian.tar.xz"
        bm = "p4lang-bmv2_1.15.0.orig.tar.gz"
        self.module("p4lang-pi", ORIGIN + pi, f'http_archive(urls=["{ORIGIN}{deb}"], sha256="{self.digest}")')
        self.module("p4lang-bmv2", ORIGIN + bm, 'bazel_dep(name="p4lang-pi", version="1")')
        self.assertEqual(sources(self.root, "p4lang-bmv2", "1"), dict.fromkeys([bm, pi, deb], self.digest))

    def test_historical_inputs_use_existing_route(self):
        self.module("p4lang-pi", "https://example.org/source.tgz", "")
        self.assertEqual(sources(self.root, "p4lang-pi", "1"), {})

    def test_reject_changed_bytes_and_path(self):
        archive = "p4lang-pi_0.1.3.orig.tar.gz"
        (self.root / archive).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            stage({archive: self.digest}, self.root, True)
        self.module("p4lang-pi", ORIGIN + "../bad", "")
        with self.assertRaisesRegex(ValueError, "Invalid archive"):
            sources(self.root, "p4lang-pi", "1")
