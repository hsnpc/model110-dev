"""Build the private Android source ZIP with the owner's original SDK settings."""

import argparse
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = "InstrumentTuner110_Android"
LOCAL = "local.properties"
WRAPPER = "gradle/wrapper/gradle-wrapper.jar"
PROJECT = {".gitignore", "README.md", "app", "build.gradle", "build.gradle.kts", "gradle",
           "gradle.properties", "gradlew", "gradlew.bat", "settings.gradle", "settings.gradle.kts"}
OMIT = {".git", ".gradle", ".idea", ".cxx", ".externalNativeBuild", "build",
        "captures", "__pycache__", "tests", "test", "androidTest", "validation"}


def check_ignore(app):
    # Test the shipped rule independently of any parent checkout or global ignore.
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", "--template=", tmp], check=True)
        (Path(tmp) / ".gitignore").write_bytes((app / ".gitignore").read_bytes())
        cmd = ["git", "-C", tmp, "-c", "core.excludesFile=" + os.devnull,
               "check-ignore", "-q", "--", LOCAL]
        if subprocess.run(cmd).returncode != 0:
            raise ValueError("The project .gitignore must exclude /local.properties")
    # An already tracked file remains tracked even after adding an ignore rule.
    repo = ["git", "-C", str(app)]
    if subprocess.run(repo + ["rev-parse", "--show-toplevel"], capture_output=True).returncode == 0:
        if subprocess.check_output(repo + ["ls-files", "--", LOCAL]):
            raise ValueError("local.properties is already in the Git index")


def build(app, settings, output, dev=None):
    if not (app / "app").is_dir():
        raise ValueError("Expected an Android project containing app/")
    check_ignore(app)
    original = settings.read_bytes()
    if not original:
        raise ValueError("Empty local.properties")
    if dev:
        with ZipFile(dev) as archive:
            for name in archive.namelist():
                if Path(name).name.lower() == LOCAL or original in archive.read(name):
                    raise ValueError("Private SDK settings found in the development archive")

    if output.suffix.lower() != ".zip" or output.resolve() in (settings.resolve(), dev and dev.resolve()):
        raise ValueError("Choose a distinct AppOnly ZIP path")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        candidate = Path(tmp) / "source.zip"
        with ZipFile(candidate, "w", compression=ZIP_DEFLATED) as archive:
            for source in sorted(app.rglob("*")):
                rel = source.relative_to(app)
                if rel.parts[0] not in PROJECT or OMIT.intersection(rel.parts):
                    continue
                if source.is_symlink() or not source.is_file():
                    continue
                if source.name.lower() == LOCAL or source.suffix.lower() in {
                    ".iml", ".zip", ".apk", ".aab", ".jks", ".keystore", ".pyc"
                }:
                    continue
                if source.resolve() == settings.resolve():
                    continue
                archive.write(source, ROOT + "/" + rel.as_posix())
            archive.writestr(ROOT + "/" + LOCAL, original)
        with ZipFile(candidate) as archive:
            names = archive.namelist()
            if archive.testzip() or ROOT + "/" + WRAPPER not in names or ROOT + "/.gitignore" not in names:
                raise ValueError("Corrupt archive or missing Gradle wrapper JAR")
            if archive.read(ROOT + "/" + LOCAL) != original:
                raise ValueError("SDK settings changed during packaging")
        candidate.replace(output)
    return len(names)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, required=True, help="Project root containing app/")
    parser.add_argument("--local", type=Path, help="Defaults to the project local.properties")
    parser.add_argument("--out", required=True, type=Path, help="Private AppOnly ZIP")
    parser.add_argument("--check-dev", type=Path, help="Also check a separate Dev ZIP for leaks")
    args = parser.parse_args()
    count = build(args.app, args.local or args.app / LOCAL, args.out, args.check_dev)
    print(f"Verified {count} files including the private SDK settings and Gradle wrapper")
