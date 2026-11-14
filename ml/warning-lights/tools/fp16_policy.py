"""Estimate what the Neural Engine's float16 does to the gate before any phone build (Core ML cannot run on Linux).

Runs the frozen policy (wl/policy.py) with each detector replaced by its PyTorch twin (the same cut network
tools/to_coreml.py converts) whose weights are rounded to float16 and whose every layer output is rounded to
float16 too, as a stand-in for ANE arithmetic. Writes COCO results for the usual scorer.
  .venv/bin/python tools/fp16_policy.py data/check3/v1 out.json [--fp32]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
import onnx
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from to_coreml import fcn_cut, fold_constants  # noqa: E402
from wl.policy import Policy  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class TorchSession:
    """onnxruntime-session look-alike over the cut network, returning the ONNX head layout [1, g*g, C]."""

    def __init__(self, onnx_path: Path, fp16: bool):
        from onnx2torch import convert

        self.m = convert(fold_constants(fcn_cut(onnx.load(str(onnx_path))))).eval()
        if fp16:
            with torch.no_grad():
                for p in self.m.parameters():
                    p.copy_(p.half().float())
                for b in self.m.buffers():
                    if b.dtype == torch.float32:
                        b.copy_(b.half().float())

            def hook(_mod, _inp, out):
                if isinstance(out, torch.Tensor) and out.dtype == torch.float32:
                    return out.half().float()
                return out

            for mod in self.m.modules():
                if not list(mod.children()):
                    mod.register_forward_hook(hook)

    def get_inputs(self):
        class I:
            name = "image"
        return [I()]

    def run(self, _names, feed):
        with torch.no_grad():
            outs = self.m(torch.from_numpy(feed["image"]))
        return [o.numpy().reshape(o.shape[0], o.shape[1], -1).transpose(0, 2, 1) for o in outs]


def main() -> None:
    set_dir, out_file = Path(sys.argv[1]), sys.argv[2]
    fp16 = "--fp32" not in sys.argv
    torch.set_num_threads(4)
    pol = Policy(ROOT / "export")
    pol.sessions = [TorchSession(ROOT / "export" / f, fp16) for f in pol.m["models"]]
    g = json.load(open(set_dir / "labels/test/annotations.json"))
    out = []
    for im in g["images"]:
        img = cv2.imread(str(set_dir / "images/test" / im["file_name"]))
        out += pol.read(img, im["id"])
        print(im["file_name"], flush=True)
    json.dump(out, open(out_file, "w"))


if __name__ == "__main__":
    main()
