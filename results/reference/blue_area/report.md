# Reference building layers: blue_area

AOI 12.9 km2 (UTM 43N). Generated 2026-12-16T10:35:36+00:00.
Heights/levels are what each source publishes - **not measurements**.

| Source | Buildings | /km2 | Built % | Area p10/p50/p90 m2 | <25 m2 % | Height % | Height p10/p50/p90/max m | Levels % |
|---|---|---|---|---|---|---|---|---|
| gba | 24,111 | 1876.2 | 22.03 | [17.1, 52.9, 274.7] | 20.9 | 100.0 | [3.6, 6.1, 8.5, 85.1] | 0.0 |
| google | 25,790 | 2006.8 | 21.4 | [16.5, 51.8, 267.7] | 21.9 | 0.0 | None | 0.0 |
| microsoft | 5,966 | 464.2 | 14.39 | [21.0, 165.7, 682.2] | 14.1 | 0.0 | None | 0.0 |
| osm | 2,392 | 186.1 | 10.22 | [211.9, 374.6, 834.3] | 0.3 | 0.3 | [5.1, 20.5, 110.0, 110.0] | 0.9 |

## Pairwise agreement (one-to-one match at IoU >= 0.5)

| Pair | Matched | Share of A % | Share of B % | F1 | Mean IoU |
|---|---|---|---|---|---|
| gba vs google | 23,722 | 98.4 | 92.0 | 0.951 | 0.998 |
| gba vs microsoft | 1,866 | 7.7 | 31.3 | 0.124 | 0.664 |
| gba vs osm | 1,483 | 6.2 | 62.0 | 0.112 | 0.743 |
| google vs microsoft | 1,891 | 7.3 | 31.7 | 0.119 | 0.663 |
| google vs osm | 1,205 | 4.7 | 50.4 | 0.086 | 0.644 |
| microsoft vs osm | 874 | 14.6 | 36.5 | 0.209 | 0.787 |

![overview](overview.png)

![density](density.png)
