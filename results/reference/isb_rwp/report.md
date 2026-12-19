# Reference building layers: isb_rwp

AOI 926.0 km2 (UTM 43N). Generated 2026-12-16T10:36:02+00:00.
Heights/levels are what each source publishes - **not measurements**.

| Source | Buildings | /km2 | Built % | Area p10/p50/p90 m2 | <25 m2 % | Height % | Height p10/p50/p90/max m | Levels % |
|---|---|---|---|---|---|---|---|---|
| gba | 1,013,276 | 1094.3 | 13.08 | [20.2, 81.2, 243.9] | 14.4 | 100.0 | [1.2, 4.4, 7.7, 85.1] | 0.0 |
| google | 1,050,110 | 1134.0 | 13.0 | [19.2, 79.1, 242.2] | 15.4 | 0.0 | None | 0.0 |
| microsoft | 312,281 | 337.2 | 10.39 | [24.6, 149.7, 683.8] | 10.3 | 0.0 | None | 0.0 |
| osm | 18,120 | 19.6 | 1.17 | [89.5, 286.9, 883.7] | 1.6 | 8.9 | [10.0, 10.0, 10.0, 130.0] | 12.6 |

## Pairwise agreement (one-to-one match at IoU >= 0.5)

| Pair | Matched | Share of A % | Share of B % | F1 | Mean IoU |
|---|---|---|---|---|---|
| gba vs google | 1,006,231 | 99.3 | 95.8 | 0.975 | 0.998 |
| gba vs microsoft | 87,728 | 8.7 | 28.1 | 0.132 | 0.646 |
| gba vs osm | 14,587 | 1.4 | 80.5 | 0.028 | 0.911 |
| google vs microsoft | 89,390 | 8.5 | 28.6 | 0.131 | 0.645 |
| google vs osm | 8,000 | 0.8 | 44.2 | 0.015 | 0.653 |
| microsoft vs osm | 7,444 | 2.4 | 41.1 | 0.045 | 0.793 |

![overview](overview.png)

![density](density.png)
