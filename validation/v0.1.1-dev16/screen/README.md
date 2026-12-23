# Rejected renewal

The wider prototype kept eligible masked-residual corrections active for up to five subsequent measurements. The parent [engineering report](../../../docs/v0.1.1-dev16/DEVELOPMENT.md) describes the failure and removal. The [prototype patch](../regression/screen/screen.patch) reverses that removal when applied to the final sources. Use a separate directory for the wider prototype, including all native caches.

The [historical comparison](history-legacy.csv) and [gain and offset comparison](offsets.csv) contain only streams that differ between the wider prototype and delivered core. Rows are matched by recording, path, setting, command, input digest and gain or start. The suffix 15 identifies the earlier published build. The suffix 16_screen identifies the discarded prototype and 16_final identifies the delivered build.

Only two of 2,880 original streams have different digests between prototypes. Both reproducers still depart and no longer regain strict confirmation. Of 1,728 offset streams, 66 differ. The wider build introduced six sustained departures with no strict return in fixed-pitch controls at +19 cents. All six resolve after removal. The other changed streams retain matching departure counts. All 68 changed streams come from the same electric guitar.
