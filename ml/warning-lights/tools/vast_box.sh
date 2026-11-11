#!/usr/bin/env bash
# Runs ON the rented vast.ai GPU box (image paddlepaddle/paddle:3.0.0-gpu-cuda11.8-cudnn8.9-trt8.6), from the
# unpacked tarball at /workspace/wl (ml/warning-lights code + data/). Start it inside tmux.
#   bash tools/vast_box.sh setup              # PaddleDetection v2.8.1 + its python deps, GPU check
#   bash tools/vast_box.sh smoke [N]          # 1 epoch on N (200) train images per stage-1 run: timing only
#   bash tools/vast_box.sh full EPOCHS        # real_only, real_synth, real_synth_aug back to back
#   bash tools/vast_box.sh stage2 WINNER EPOCHS
# Progress: runs/box.log; a run is done when runs/<run>/train_info.json exists; runs/DONE_<step> at the end.
set -euo pipefail
cd "$(dirname "$0")/.."
PD=/workspace/PaddleDetection
# CPUs this container may really use: the cgroup quota, not nproc (one 11-11 host showed nproc 48 with a
# 2-CPU quota and an advertised cpu_cores_effective of 16; mosaic dataloading then ran at ~25 img/s).
cpus() {
  local q p
  if [ -r /sys/fs/cgroup/cpu.max ]; then read -r q p < /sys/fs/cgroup/cpu.max
  else q=$(cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us 2>/dev/null || echo -1); p=$(cat /sys/fs/cgroup/cpu/cpu.cfs_period_us 2>/dev/null || echo 100000); fi
  if [ "$q" = max ] || [ "${q:--1}" -le 0 ] 2>/dev/null; then nproc; else echo $(( q / p )); fi
}
NCPU=$(cpus)
WORKERS=${WORKERS:-$(( NCPU > 14 ? 14 : (NCPU > 3 ? NCPU - 1 : 2) ))}
mkdir -p runs
log() { echo "[$(date -u +%H:%M:%S)] $*" | tee -a runs/box.log; }

case "${1:-}" in
setup)
  [ -d "$PD" ] || git clone -q --depth 1 --branch v2.8.1 https://github.com/PaddlePaddle/PaddleDetection "$PD"
  (cd "$PD" && git rev-parse HEAD) | tee -a runs/box.log
  log "cgroup CPUs $NCPU (nproc $(nproc)), dataloader workers $WORKERS"
  # the PaddleDetection requirements that ppdet imports at load time (MOT/lane extras included), numpy < 2
  pip install -q "numpy<2" opencv-python-headless==4.10.0.84 pycocotools typeguard terminaltables shapely tqdm \
    scipy scikit-image scikit-learn matplotlib pandas cloudpickle pyyaml six imageio 2>&1 | tail -3
  pip install -q --no-deps imgaug==0.4.0 2>&1 | tail -1
  python -c "import paddle; print('paddle', paddle.__version__, 'cuda', paddle.version.cuda()); paddle.utils.run_check()" 2>&1 | tail -3 | tee -a runs/box.log
  (cd "$PD" && python -c "import ppdet; print('ppdet ok')") 2>&1 | grep -v Warning | tail -1 | tee -a runs/box.log
  ;;
smoke)
  N=${2:-200}
  for r in real_only real_synth_aug; do
    log "smoke $r start"; t0=$(date +%s)
    python run.py train --run "$r" --smoke "$N" --pd "$PD" --workers "$WORKERS"
    log "smoke $r done $(( $(date +%s) - t0 ))s"
  done
  touch runs/DONE_smoke
  ;;
full)
  E=${2:?epochs}
  for r in real_only real_synth real_synth_aug; do
    [ -f "runs/$r/train_info.json" ] && { log "$r already done"; continue; }
    log "$r start ($E epochs, $WORKERS workers)"; t0=$(date +%s)
    python run.py train --run "$r" --epochs "$E" --pd "$PD" --workers "$WORKERS" || { log "$r FAILED"; exit 1; }
    log "$r done $(( $(date +%s) - t0 ))s"
  done
  touch runs/DONE_full
  ;;
stage2)
  W=${2:?winner}; E=${3:?epochs}
  INIT=$(python -c "from pathlib import Path; from wl.train import find_weights; print(find_weights(Path('runs/$W')))")
  log "stage2 from $W ($INIT), $E epochs"; t0=$(date +%s)
  python run.py train --run stage2 --epochs "$E" --init "$INIT" --pd "$PD" --workers "$WORKERS" || { log "stage2 FAILED"; exit 1; }
  log "stage2 done $(( $(date +%s) - t0 ))s"
  touch runs/DONE_stage2
  ;;
finetune)
  R=${2:?run}; W=${3:?init run}; E=${4:?epochs}
  INIT=$(python -c "from pathlib import Path; from wl.train import find_weights; print(find_weights(Path('runs/$W')))")
  log "$R from $W ($INIT), $E epochs"; t0=$(date +%s)
  python run.py train --run "$R" --epochs "$E" --init "$INIT" --pd "$PD" --workers "$WORKERS" || { log "$R FAILED"; exit 1; }
  log "$R done $(( $(date +%s) - t0 ))s"
  touch "runs/DONE_$R"
  ;;
*) echo "usage: $0 setup|smoke [N]|full EPOCHS|stage2 WINNER EPOCHS|finetune RUN INIT_RUN EPOCHS" >&2; exit 2 ;;
esac
