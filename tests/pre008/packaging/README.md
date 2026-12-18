# Private Android source package

This helper prepares the owner's next AppOnly ZIP. It preserves the supplied SDK settings byte for byte, including Windows path escapes and line endings. Keep this ZIP private. Keep the source repository's root `.gitignore` rule for `/local.properties`.

Run from this directory with Python 3 and Git. Set APP to the project containing app/, LOCAL to the owner's supplied settings file and DEV_ZIP to the separate development archive.

~~~sh
python3 app_only.py --app "$APP" --local "$LOCAL" --check-dev "$DEV_ZIP" --out InstrumentTuner110_Android_v0.0.8_AppOnly.zip
~~~

Omit `--local` to use the settings in the project root. The optional `--check-dev` inspects an existing Dev ZIP for a file named local.properties or a direct copy of its exact content. It does not rewrite that archive. The project itself stays untouched. The output replaces any prior file at the selected output path after verification.

The helper includes the current Android project layout and Gradle wrapper. Update PROJECT if the top-level build layout changes. It tests the project's ignore rule in an isolated Git repository. An already tracked settings file also stops the export when running against a checkout. Run `python3 -B test_packaging.py -v` to repeat the four disposable tests. They use a fictitious D-drive SDK path. No private file is bundled with this preparation kit.
