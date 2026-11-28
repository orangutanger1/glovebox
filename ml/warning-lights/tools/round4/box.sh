#!/usr/bin/env bash
# Round 4 on the GPU box, from /workspace/wl: setup, fine-tune v640f (from v640e) and v640g (from v640d), export
# both to ONNX (raw head, opset 13). Progress in runs/box.log; runs/DONE_round4 when everything is done.
set -euo pipefail
cd /workspace/wl
E=${EPOCHS:-5}
[ -f runs/SETUP_ok ] || { bash tools/vast_box.sh setup; touch runs/SETUP_ok; }
pip install -q paddle2onnx==2.0.1 2>&1 | tail -1
# paddle2onnx pulls numpy 2; ppdet (imgaug) needs numpy < 2
pip install -q "numpy<2" 2>&1 | tail -1
bash tools/vast_box.sh finetune v640f v640e "$E"
bash tools/vast_box.sh finetune v640g v640d "$E"
mkdir -p export/r4
python - <<'P'
from pathlib import Path
from wl.export import export
for run, name in (("v640g", "wl-d.onnx"), ("v640f", "wl-e.onnx")):
    rd = Path("runs") / run
    cfg = next((rd / "config").glob("*.yml"))
    print(export(rd.resolve(), cfg.resolve(), Path("/workspace/PaddleDetection"), Path("export/r4").resolve() / name), flush=True)
P
echo "[$(date -u +%H:%M:%S)] round4 export done" | tee -a runs/box.log
touch runs/DONE_round4
