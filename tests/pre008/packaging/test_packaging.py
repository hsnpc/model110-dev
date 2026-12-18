"""Exercise the private ZIP rule with a disposable project and invented data."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import subprocess
import unittest

from app_only import build, ROOT, LOCAL, WRAPPER


class TestPackaging(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        self.app = folder / ROOT
        self.settings = folder / LOCAL
        self.output = folder / "private.zip"
        self.dev = folder / "dev.zip"
        self.settings.write_bytes(b"# Synthetic test\r\nsdk.dir=D\\:\\\\Example\\\\Sdk\r\n")
        for path in ["app/build.gradle", "gradlew", WRAPPER, LOCAL, "app/build/x", "app/" + LOCAL,
                     "tests/example.cpp", "app/release/x.apk", ".gradle/tmp"]:
            f = self.app / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("dummy")
        (self.app / ".gitignore").write_text("/local.properties\n")

    def test_export(self):
        with ZipFile(self.dev, "w") as z:
            z.writestr("tests/suite.py", "dummy")
        build(self.app, self.settings, self.output, self.dev)
        with ZipFile(self.output) as z:
            self.assertEqual(z.read(ROOT + "/" + LOCAL), self.settings.read_bytes())
            self.assertEqual(set(z.namelist()), {ROOT + "/" + f for f in
                (".gitignore", WRAPPER, "gradlew", "app/build.gradle", LOCAL)})
        self.assertEqual((self.app / LOCAL).read_text(), "dummy")

    def test_missing_rule(self):
        (self.app / ".gitignore").write_text(".gradle/\n")
        with self.assertRaisesRegex(ValueError, "gitignore"):
            build(self.app, self.settings, self.output)

    def test_tracked(self):
        subprocess.run(["git", "init", "-q", self.app], check=True)
        subprocess.run(["git", "-C", self.app, "add", "-f", LOCAL], check=True)
        with self.assertRaisesRegex(ValueError, "Git index"):
            build(self.app, self.settings, self.output)

    def test_dev_leak(self):
        for name, content in [("sub/" + LOCAL, b"anything"), ("renamed.txt", self.settings.read_bytes())]:
            with ZipFile(self.dev, "w") as z:
                z.writestr(name, content)
            with self.assertRaisesRegex(ValueError, "development"):
                build(self.app, self.settings, self.output, self.dev)
            self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
