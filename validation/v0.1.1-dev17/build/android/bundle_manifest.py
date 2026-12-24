"""Validate base module defaults and Bundletool's 16 KiB page setting."""
from pathlib import Path
import json
import re
import sys
import xml.etree.ElementTree as ET


app, xml, config = (Path(p) for p in sys.argv[1:])
root = ET.parse(xml).getroot()
ns = '{http://schemas.android.com/apk/res/android}'
version = re.search(r'versionName "([^"]+)"', (app / 'app/build.gradle').read_text()).group(1)
assert root.get('package') == 'com.model110.tuner'
assert root.get(ns+'versionCode') == '19' and root.get(ns+'versionName') == version
assert root.get(ns+'compileSdkVersion') == '36'
sdk = root.find('uses-sdk')
assert sdk.get(ns+'minSdkVersion') == '26' and sdk.get(ns+'targetSdkVersion') == '36'
permissions = {p.get(ns+'name') for p in root.findall('uses-permission')}
assert permissions == {'android.permission.MODIFY_AUDIO_SETTINGS', 'android.permission.RECORD_AUDIO'}
app_node = root.find('application')
assert app_node.get(ns+'debuggable', 'false') == 'false'
assert app_node.get(ns+'extractNativeLibs') == 'false'
activity = app_node.find('activity')
assert activity.get(ns+'name') == 'com.model110.tuner.MainActivity'
assert activity.get(ns+'exported') == 'true'
assert activity.find('intent-filter/action').get(ns+'name') == 'android.intent.action.MAIN'
assert activity.find('intent-filter/category').get(ns+'name') == 'android.intent.category.LAUNCHER'
native = json.loads(config.read_text())['optimizations']['uncompressNativeLibraries']
assert native['enabled'] and native['alignment'] == 'PAGE_ALIGNMENT_16K'
print('PASS', version, 'base module package, permissions, activity, SDK, uncompressed native libraries, 16 KiB alignment')
