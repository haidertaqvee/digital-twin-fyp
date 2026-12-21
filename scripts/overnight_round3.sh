#!/usr/bin/env bash
# Overnight queue 2026-12-19 (plan: docs/plans/overnight_2026-12-19_round3.md). Runs in order; each step logs to
# results/models/pilot/logs/<step>.log and STATUS.txt. A failed step is recorded and the queue moves on (no retry loops).
# Prereqs (done interactively): LiDAR footprints, image-frame labels, pilot tiles + labels + splits, round 2 city map.
cd "$(dirname "$0")/.." || exit 1
PY=envs/digital-twin/python.exe
T=data/interim/north_strip_lidar_tiles
L=$T/lidar_labels_image_frame.parquet
IMG=data/raw/imagery/vegas_north_strip_wv3_ps-rgb_20151022.tif
O=results/models/pilot; mkdir -p $O/logs
R2=models/buildings/round2_dinov3/buildings_unet_r34_best.pth
R1=models/buildings/round1/buildings_unet_r34_best.pth
R3=models/buildings/round3_dinov3_lidar; R3S=models/buildings/round3_dinov3_lidar_seed7; R3B=models/buildings/round3b_r34_lidar
SENS=configs/sensors/vegas_wv3_rgb.yaml
COMMON="--tiles $T --sensor $SENS --crop 512 --size-weights 1,1,1,2,3 --oversample-large 3 --shadows 0.4 --num-workers 0 --batch-size 8"
STATUS=$O/logs/STATUS.txt; echo "[$(date '+%F %H:%M')] queue started" >> $STATUS
step() { local name=$1; shift; echo "[$(date +%H:%M)] start $name" | tee -a $STATUS
  "$@" > $O/logs/$name.log 2>&1; local rc=$?; echo "[$(date +%H:%M)] end   $name exit $rc" | tee -a $STATUS; return $rc; }
ev() { step "$1" $PY -u scripts/eval_pilot_block.py --labels $L --tiles $T "${@:2}"; }
# best pixel-IoU threshold from a val sweep (falls back to 0.5)
best_th() { $PY -c "import json,sys;s=json.load(open(sys.argv[1])).get('sweep',{});print(max(s,key=lambda k:s[k]['iou']) if s else 0.5)" "$1" 2>/dev/null || echo 0.5; }

# 1  BEFORE: round 2 (DINOv3, SpaceNet labels only). Threshold picked on val, applied to test.
[ -f $O/round2_prob_scene.tif ] || step r2_predict_scene $PY -u scripts/predict_scene.py --ckpt $R2 --tta --image $IMG --out $O/round2_prob_scene.tif
ev r2_eval_val  --prob $O/round2_prob_scene.tif --split val --sweep --out $O/round2_val
ev r2_eval_test --prob $O/round2_prob_scene.tif --split test --out $O/round2_test
TH2=$(best_th $O/round2_val/eval.json); echo "round 2 val threshold $TH2" >> $STATUS
ev r2_eval_test_th --prob $O/round2_prob_scene.tif --split test --threshold $TH2 --out $O/round2_test_th

# 2  ROUND 3: DINOv3 fine-tuned from round 2 on the pilot LiDAR labels (train blocks only)
step r3_train $PY -u src/models/train_buildings.py $COMMON --arch dinov3_sat --init-from $R2 --lr 5e-5 --epochs 30 --patience 4 --ckpt-dir $R3
step r3_predict_scene $PY -u scripts/predict_scene.py --ckpt $R3/buildings_unet_r34_best.pth --tta --image $IMG --out $O/round3_prob_scene.tif
ev r3_eval_val  --prob $O/round3_prob_scene.tif --split val --sweep --out $O/round3_val
ev r3_eval_test --prob $O/round3_prob_scene.tif --split test --out $O/round3_test
TH3=$(best_th $O/round3_val/eval.json); echo "round 3 val threshold $TH3" >> $STATUS
ev r3_eval_test_th --prob $O/round3_prob_scene.tif --split test --threshold $TH3 --out $O/round3_test_th
# did round 3 forget SpaceNet? same 135 tiles, no-data masked (compare round1/2 *_nd)
step r3_eval_spacenet $PY -u src/models/eval_footprints.py --ckpt $R3/buildings_unet_r34_best.pth --tta --mask-nodata --out results/models/footprints_eval/round3_dinov3_lidar_tta_nd

# 3  ABLATION: round 1 U-Net R34 fine-tuned on the same labels (is the gain the encoder or the labels?)
step r3b_train $PY -u src/models/train_buildings.py $COMMON --arch unet_r34 --init-from $R1 --lr 1e-4 --epochs 30 --patience 4 --ckpt-dir $R3B
step r3b_predict_test $PY -u scripts/predict_scene.py --ckpt $R3B/buildings_unet_r34_best.pth --tta --image $IMG --tiles $T --split test --out $O/round3b_prob_test.tif
ev r3b_eval_test --prob $O/round3b_prob_test.tif --split test --out $O/round3b_test

# 4  THE CITY LAYER: round 3 outlines for the whole 4 x 4 km (training blocks included: a layer, not a test score),
#    then LiDAR heights + roof types for every one of them
ev r3_city --prob $O/round3_prob_scene.tif --split all --threshold $TH3 --out $O/round3_city
step r3_roofs $PY -u src/geometry/roofs.py --footprints $O/round3_city/pred_regA.parquet --out results/geometry/roofs_north_strip_round3

# 5  REPEAT: round 3 with a second seed, for error bars on the test block
step r3s_train $PY -u src/models/train_buildings.py $COMMON --arch dinov3_sat --init-from $R2 --lr 5e-5 --epochs 30 --patience 4 --seed 7 --ckpt-dir $R3S
step r3s_predict_test $PY -u scripts/predict_scene.py --ckpt $R3S/buildings_unet_r34_best.pth --tta --image $IMG --tiles $T --split test --out $O/round3s_prob_test.tif
ev r3s_eval_test --prob $O/round3s_prob_test.tif --split test --threshold $TH3 --out $O/round3s_test_th
echo "[$(date '+%F %H:%M')] queue finished" | tee -a $STATUS
