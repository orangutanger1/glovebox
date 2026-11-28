#!/usr/bin/env bash
# Round 5 on the GPU box: train PP-PicoDet-M at 640x640 on v1 + synth2 + synth5, then export to ONNX.
set -euo pipefail
cd "$(dirname "$0")/../.."
PD=/workspace/PaddleDetection
EPOCHS=${EPOCHS:-28}
[ -f runs/SETUP_ok ] || { bash tools/vast_box.sh setup; touch runs/SETUP_ok; }
pip install -q paddle2onnx 2>&1 | tail -2 || true

if [ ! -f runs/DONE_m640 ]; then
  cpus() {
    local q p
    if [ -r /sys/fs/cgroup/cpu.max ]; then read -r q p < /sys/fs/cgroup/cpu.max
    else q=$(cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us 2>/dev/null || echo -1); p=$(cat /sys/fs/cgroup/cpu/cpu.cfs_period_us 2>/dev/null || echo 100000); fi
    if [ "$q" = max ] || [ "${q:--1}" -le 0 ] 2>/dev/null; then nproc; else echo $(( q / p )); fi
  }
  NCPU=$(cpus)
  WORKERS=${WORKERS:-$(( NCPU > 14 ? 14 : (NCPU > 3 ? NCPU - 1 : 2) ))}
  echo "[$(date -u +%H:%M:%S)] m640 start ($EPOCHS epochs, $WORKERS workers)" | tee -a runs/box.log
  t0=$(date +%s)
  python run.py train --run m640 --epochs "$EPOCHS" --pd "$PD" --workers "$WORKERS"
  echo "[$(date -u +%H:%M:%S)] m640 done $(( $(date +%s) - t0 ))s" | tee -a runs/box.log
  touch runs/DONE_m640
fi

mkdir -p export/r5
python - <<'PY'
from pathlib import Path
from wl.export import export
export(Path("runs/m640"), Path("configs/picodet_wl_m640.yml"), Path("/workspace/PaddleDetection"), Path("export/r5/wl-m.onnx"))
PY
touch runs/DONE_r5
echo "[$(date -u +%H:%M:%S)] DONE_r5" | tee -a runs/box.log
