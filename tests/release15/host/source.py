"""Verify source metadata, ignore paths, localization, and packaging inputs."""
import sys
from pathlib import Path
import re
import subprocess as sp
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile


base = Path(sys.argv[1])
app = Path(sys.argv[2])
for f in ("local.properties", "README.md", "gradle/wrapper/gradle-wrapper.jar",
          "build.gradle.kts", "gradle/wrapper/gradle-wrapper.properties",
          "settings.gradle", "app/src/main/AndroidManifest.xml"):
    assert (app/f).read_bytes() == (base/f).read_bytes(), f
assert r'sdk.dir=D\:\\Android\\SDK' in (app/"local.properties").read_text()
gradle = (app/"app/build.gradle").read_text()
assert gradle == (base/"app/build.gradle").read_text().replace("versionCode 14","versionCode 15").replace('versionName "0.0.14"','versionName "0.0.15"')
with ZipFile(app/"gradle/wrapper/gradle-wrapper.jar") as jar:
    assert jar.testzip() is None and "org/gradle/wrapper/GradleWrapperMain.class" in jar.namelist()
print("Version metadata, SDK location, README, wrapper and build configuration passed")
with tempfile.TemporaryDirectory() as folder:
    sp.run(["git", "init", "--quiet", folder], check=True)
    repo=Path(folder)
    (repo/".gitignore").write_bytes((app/".gitignore").read_bytes())
    for f, expected in (("app/release/app-release.aab", 0), ("app/release/app-release.apk",0),
                        ("app/release/output-metadata.json",0), ("local.properties",0), 
                        ("app/src/main/assets/index.html",1), ("app/build.gradle",1),
                        ("app/src/release/AndroidManifest.xml",1)):
        assert sp.run(["git","check-ignore","--quiet",f],cwd=repo).returncode == expected, f
print("APK, AAB, metadata and local.properties ignore coverage passed")
xml=list((app/"app/src/main").rglob("*.xml"))
for f in xml:
    ET.parse(f)
assets=app/"app/src/main/assets"
for f in assets.glob("*.js"):
    sp.run(["node","--check",f],check=True)
print(len(xml), "XML files parsed, both JS files passed syntax check")
html=(assets/"index.html").read_text()
js=(assets/"app.js").read_text()
assert 'class="m90-version-pill font-mono-num">v0.0.15</span>' in html
v=15
versions = re.findall(r'm90-changelog-ver font-mono-num">v0\.0\.(\d+)<', html)
assert versions == [str(x) for x in reversed(range(1,v+1))], versions
keys = re.findall(r'data-i18n="(changelog\d{3}_\d+)">([^<]+)</li>', html)
assert len(set(k for k,_ in keys)) == len(keys)
for key, default in keys:
    values = re.findall(r"^\s*"+key+r":\s*'(.+?)',?\s*$", js, re.MULTILINE)
    assert len(values)==2 and all(values), (key,values)
    if key.startswith("changelog015_"):
        assert values[0] == default and re.search("[가-힣]",values[1])
assert any(k.startswith(f"changelog{v:03}_") for k,_ in keys)
print(len(keys),"localized history bullets for",v,"versions passed")
