#!/usr/bin/env bash
# Overnight queue 2026-12-21: round 4 = round 3 fine-tuned with dark large roofs oversampled (the gravel / tar roofs
# round 3 under-segments). Plan: docs/plans/geometry_regc_2026-12-21.md section "Overnight: dark large roofs".
# Round 3 outputs are never overwritten; round 4 only replaces round 3 if the morning review says so.
cd "$(dirname "$0")/.." || exit 1
PY=envs/digital-twin/python.exe
T=data/interim/north_strip_lidar_tiles; L=$T/lidar_labels_image_frame.parquet
IMG=data/raw/imagery/vegas_north_strip_wv3_ps-rgb_20151022.tif
O=results/models/pilot; mkdir -p $O/logs
R3=models/buildings/round3_dinov3_lidar/buildings_unet_r34_best.pth; R4=models/buildings/round4_dinov3_dark
SENS=configs/sensors/vegas_wv3_rgb.yaml
STATUS=$O/logs/STATUS_round4.txt; echo "[$(date '+%F %H:%M')] round 4 queue started" >> $STATUS
step() { local name=$1; shift; echo "[$(date +%H:%M)] start $name" | tee -a $STATUS
  "$@" > $O/logs/$name.log 2>&1; local rc=$?; echo "[$(date +%H:%M)] end   $name exit $rc" | tee -a $STATUS; return $rc; }
ev() { step "$1" $PY -u scripts/eval_pilot_block.py --labels $L --tiles $T "${@:2}"; }
best_th() { $PY -c "import json,sys;s=json.load(open(sys.argv[1])).get('sweep',{});print(max(s,key=lambda k:s[k]['iou']) if s else 0.5)" "$1" 2>/dev/null || echo 0.5; }

[ -f $T/dark_large.json ] || step r4_tag $PY -u scripts/dark_large_roofs.py tag
step r4_train $PY -u src/models/train_buildings.py --tiles $T --sensor $SENS --crop 512 --size-weights 1,1,1,3,5 \
  --oversample-large 3 --oversample-dark 4 --shadows 0.4 --num-workers 0 --batch-size 8 \
  --arch dinov3_sat --init-from $R3 --lr 3e-5 --epochs 20 --patience 4 --ckpt-dir $R4 || exit 1
step r4_predict_scene $PY -u scripts/predict_scene.py --ckpt $R4/buildings_unet_r34_best.pth --tta --image $IMG --out $O/round4_prob_scene.tif
ev r4_eval_val --prob $O/round4_prob_scene.tif --split val --sweep --out $O/round4_val
TH4=$(best_th $O/round4_val/eval.json); echo "round 4 val threshold $TH4" >> $STATUS
ev r4_eval_test_th --prob $O/round4_prob_scene.tif --split test --threshold $TH4 --out $O/round4_test_th
for s in val test; do
  step r4_dark_$s $PY -u scripts/dark_large_roofs.py score --prob $O/round4_prob_scene.tif --split $s --threshold $TH4 --out $O/round4_dark_$s.json
done
step r4_eval_spacenet $PY -u src/models/eval_footprints.py --ckpt $R4/buildings_unet_r34_best.pth --tta --mask-nodata --save-masks \
  --out results/models/footprints_eval/round4_dinov3_dark_tta_nd
echo "[$(date '+%F %H:%M')] round 4 queue finished" >> $STATUS; touch $O/logs/ROUND4_DONE
