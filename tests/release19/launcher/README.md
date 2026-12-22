# Instrument Tuner 110 launcher

The master is the supplied Model110.svg, SHA-256
`78ff004efb61daad3c630352c3f76987213f5826f6de680ff29d1bfee0656783`.
Node.js 24, Inkscape 1.4 and ImageMagick 7.1 were used on Linux. The generator
only accepts this master layout. It renders gradients, clipping and shadows
offline. No model, network service or Android runtime SVG decoder is involved.

Run in this folder:

```sh
node launcher.mjs Model110.svg .
node check-icon.mjs res
bash preview.sh
```

Copy the generated res/ contents over app/src/main/res/. When upgrading from
0.0.18 remove the two obsolete drawable/ic_launcher_background.xml and
drawable/ic_launcher_foreground.xml files. Keep both manifest icon references.
The minimum SDK is 26. The v26 adaptive XML serves regular and round icons.
The v33 XML adds a monochrome alpha mask with clearances at intersecting
shapes. Colors in the themed preview are examples chosen for contrast.

The launcher uses five density buckets (108, 162, 216, 324 and 432 pixels).
The opaque background extends into the bleed and the violin, sound waves and
fork sit on a separate transparent layer. The check measures the farthest pixel
center with alpha at least 128 from the icon center. All layers pass the
33 dp radius limit. Soft shadows may extend beyond the safe circle.
The PNG is a simulated mask preview, not a capture from a device. Check round,
rounded-square and themed launchers on real devices before release.
