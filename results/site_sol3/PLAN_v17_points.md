# Site v17 — LiDAR points + glass nav (plan, awaiting approval)

Backup before changes: `backups/v16_2026-12-18/` (index.html + ns_roads.json) and artifact version 1797590921-66e8.

## 1. Opening Earth — keep as is, add a few nano particles
- Day Earth + aurora unchanged.
- ~150 tiny purple/gold points drift around the Earth at the start (barely there).
- As you scroll toward mid-scroll, the count grows smoothly (150 → ~60k) and they swirl in toward the globe:
  they become the LiDAR point cloud of the next step. One particle system, no pop.

## 2. Mid-scroll city — points, then towers
- The swirling particles land on the globe's land as city point clouds (positions from the same night-lights city map),
  purple on the ground, gold on rising points, glowing (additive, GPU points, very cheap).
- Points assemble on scroll (scattered → settled), then the glass towers grow up out of the point clusters
  (the existing towers, timed after the points settle). Message: scan → 3D model.
- Points fade back to a light dusting once the towers stand.

## 3. Final pilot city
- Keep: satellite tile + glowing OSM roads + outlines.
- Later (after LoD2 exists): swap in the real roofs-v2 3D buildings as the "built from points" result.

## 4. Section visuals
- Model: real pilot-city LiDAR points (subsampled from the 2016 tiles) that turn into the model's building outlines.
- LiDAR: 3–4 real houses from roofs v2 (hip / gable / flat / complex), points coloured by roof plane, slowly rotating.
- Data: cleaner cards — waiting for the user's example designs. Roadmap: not changed now.

## 5. Navigation bar — frosted glass + grain
- Floating pill, strong backdrop blur + saturation, fine film-grain noise overlay (SVG turbulence, ~4% opacity),
  1 px light border with a soft purple→gold gradient edge, inner top highlight.
- Font: Inter Tight (or Geist) — modern grotesk; active link = glass chip; CTA keeps the purple button but glassier.
- Gets slightly more opaque after scrolling.

## Budget
- Points: one `THREE.Points` buffer (≤ 60k desktop, ≤ 20k mobile), additive blending, no shadows.
- Section point data: small binary/JSON files (≤ 1 MB total) exported by a script from the LiDAR + roofs v2.
