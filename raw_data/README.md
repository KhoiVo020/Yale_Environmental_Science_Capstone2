# Project data

The repository includes the inputs needed to regenerate the tables and chart. The analysis reads these files without modifying them.

| Folder | Included inputs | Snapshot date |
| --- | --- | --- |
| [Population](population/source_notes.md) | California Census extract with all 24 population groups and the national 2020 county-code lookup | November 19, 2026 |
| [Boundaries](boundaries/README.md) | Two unsimplified 2020 TIGER/Line features in WGS84 GeoJSON, with [metadata](boundaries/source_metadata.json) | November 19, 2026 |
| [Land cover](land_cover/README.md) | Three 30 m Annual NLCD GeoTIFFs for 2000, 2010 and 2020, with [metadata](land_cover/source_metadata.json) | December 17, 2026 |

The linked notes give the public sources, preparation steps and checksums. Only the optional `0_` scripts refresh these snapshots. The full national files are unnecessary for the [analysis workflow](../README.md#reproduce-the-analysis).
