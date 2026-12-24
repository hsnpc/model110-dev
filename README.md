# Instrument Tuner 110 · development kit 0.1.1-dev17

[Validation report](validation/v0.1.1-dev17/README.md) · [Offline case viewer](validation/v0.1.1-dev17/index.html) · [Engine changes](docs/v0.1.1-dev17/DEVELOPMENT.md) · [Reproduction](tests/v0.1.1-dev17/README.md) · [Earlier versions](docs/README.md)

This development build changes how MONO publishes the pitch when a resolved fundamental separates from a weaker second partial. In the original six-size panel the number of post-arrival departures falls from 1,610 to 1,600 and unresolved movements fall from 637 to 633. The historical score remains at 232 and 67. See the report for independent confirmation, adverse cases, reference sensitivity and coverage.

Extract this archive before opening the local viewer. Its case selector covers the previously affected traces. Use the report tables for the full denominator. Inspecting the results needs no audio. Replay requires the matching Android sources and test recordings. Raw private recordings and signing material are excluded.

Keep this kit in the model110-devkit repository. The [app patch](docs/v0.1.1-dev17/model110-dev17.patch) applies in the separate model110 dev16 source tree. The dev17 AppOnly ZIP already includes these edits. The Changes archive overlays both dev16 trees by repository name. No repository history is included.
