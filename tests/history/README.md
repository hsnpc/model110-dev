# Version History checks

Run from the development kit root with the Android project in the sibling `InstrumentTuner110_Android` folder. Both scripts accept a different Android root as their first argument.

```sh
node tests/history/check_history.cjs
bash tests/history/check_history_qt.sh
```

The Node.js check uses built-in modules only. It parses the bundled JavaScript and exercises the About handlers with DOM stubs. It checks Android version metadata, entries from v0.0.7 through v0.0.1, English and Korean strings, navigation, scroll reset, and CSS constraints. It does not render the UI.

The optional layout check uses 3D Slicer 5.12 with Qt WebEngine, Python, the Qt offscreen plugin and GNU timeout. Override `SLICER_BIN` and `QT_QPA_PLATFORM_PLUGIN_PATH` if needed. The script copies four web assets to a temporary directory and opens the About screen at four viewport sizes. It sets `scrollTop`, checks the last changelog item and header position, then reopens the view. Use a trusted local project. No app files are edited.

The reference output in [history-layout.json](../../validation/v007/history-layout.json) preserves the exact localized window titles. Touch gestures, WebView behavior on a physical Android device and accessibility scaling require device checks.
