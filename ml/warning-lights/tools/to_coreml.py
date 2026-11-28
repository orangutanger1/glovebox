"""Core ML versions of the detectors for the iPhone Neural Engine (plan Task 7, on-device budget).

export/wl-{d,e}.onnx (raw head) -> cut before the head's flatten (so the network is fully convolutional and any
traced size generalises) -> constants folded into initializers -> PyTorch (onnx2torch) -> traced -> Core ML ML
Program, float16, input [1, 3, S, S] for S in the policy's sizes (enumerated shapes: the Neural Engine wants
static shapes). Outputs cls0..3 [1, C, g, g] (scores, already sqrt(cls * quality)) and reg0..3 [1, 32, g, g]
(DFL logits) per stride 8/16/32/64: the ONNX head outputs before reshape [1, g*g, *]; decode/NMS happen after.
  .venv/bin/python tools/to_coreml.py export/coreml
Core ML cannot run on Linux: check the result on macOS (tools/check_coreml.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import numpy_helper as nh

ROOT = Path(__file__).resolve().parents[1]
SIZES = (320, 640, 832, 1024)


def fold_constants(m: onnx.ModelProto) -> onnx.ModelProto:
    """Paddle exports weights as Constant nodes; onnx2torch wants initializers."""
    keep = []
    for n in m.graph.node:
        if n.op_type == "Constant" and n.attribute and n.attribute[0].name == "value":
            t = nh.to_array(n.attribute[0].t)
            m.graph.initializer.append(nh.from_array(t, n.output[0]))
        else:
            keep.append(n)
    del m.graph.node[:]
    m.graph.node.extend(keep)
    return m


def fcn_cut(m: onnx.ModelProto) -> onnx.ModelProto:
    """Outputs at the [1, C, g, g] maps: score outputs are Transpose <- Reshape <- Sqrt <- Reshape(x, Shape) <- x, box
    outputs Transpose <- Reshape <- x. New outputs cls{i} = Sqrt(x), reg{i} = x; the rest of the tail is pruned."""
    from onnx import TensorProto as T, helper as h

    prod = {o: n for n in m.graph.node for o in n.output}

    def up(t, op):
        while prod[t].op_type == "Identity":
            t = prod[t].input[0]
        if prod[t].op_type != op:
            raise ValueError(f"{t}: {prod[t].op_type} != {op}")
        return prod[t]
    outs = [o.name for o in m.graph.output]
    new, half = [], len(outs) // 2
    for i, o in enumerate(outs):
        t = up(up(o, "Transpose").input[0], "Reshape").input[0]
        if i < half:
            sq = up(t, "Sqrt")
            inp = sq.input[0]
            while inp in prod and prod[inp].op_type == "Identity":
                inp = prod[inp].input[0]
            if inp in prod and prod[inp].op_type == "Reshape":
                x = prod[inp].input[0]
                m.graph.node.append(h.make_node("Sqrt", [x], [f"cls{i}"]))
            else:
                # newer paddle2onnx puts Sqrt directly on the [1, C, g, g] map without an inner Reshape
                m.graph.node.append(h.make_node("Identity", [t], [f"cls{i}"]))
            new.append(f"cls{i}")
        else:
            m.graph.node.append(h.make_node("Identity", [t], [f"reg{i - half}"]))
            new.append(f"reg{i - half}")
    del m.graph.output[:]
    m.graph.output.extend(h.make_tensor_value_info(n, T.FLOAT, None) for n in new)
    need, keep = set(new), []
    for n in reversed(m.graph.node):
        if any(o in need for o in n.output):
            keep.append(n)
            need |= set(n.input)
    del m.graph.node[:]
    m.graph.node.extend(reversed(keep))
    return m


def strip_identities(m: onnx.ModelProto) -> onnx.ModelProto:
    """Collapse internal Identity pass-through nodes (inserted by newer paddle2onnx) so shape inference succeeds."""
    outs = {o.name for o in m.graph.output}
    alias: dict[str, str] = {}
    keep = []
    for n in m.graph.node:
        for i, x in enumerate(n.input):
            while x in alias:
                x = alias[x]
            n.input[i] = x
        if n.op_type == "Identity" and n.output[0] not in outs:
            alias[n.output[0]] = n.input[0]
        else:
            keep.append(n)
    del m.graph.node[:]
    m.graph.node.extend(keep)
    return m


def convert(src: Path, dst: Path) -> None:
    import coremltools as ct
    import torch
    from onnx2torch import convert as to_torch

    m = strip_identities(fold_constants(fcn_cut(onnx.load(str(src)))))
    del m.graph.value_info[:]
    for d, v in zip(m.graph.input[0].type.tensor_type.shape.dim, (1, 3, 640, 640)):
        d.ClearField("dim_param")
        d.dim_value = v
    m = onnx.shape_inference.infer_shapes(m)
    tm = to_torch(m).eval()
    ex = torch.rand(1, 3, 640, 640)
    traced = torch.jit.trace(tm, ex)
    shape = ct.EnumeratedShapes(shapes=[[1, 3, s, s] for s in SIZES], default=[1, 3, 640, 640])
    ml = ct.convert(
        traced,
        inputs=[ct.TensorType(name="image", shape=shape, dtype=np.float32)],
        outputs=[ct.TensorType(name=f"cls{i}") for i in range(4)] + [ct.TensorType(name=f"reg{i}") for i in range(4)],
        convert_to="mlprogram",
        compute_precision=ct.precision.FLOAT16,
        minimum_deployment_target=ct.target.iOS16,
    )
    ml.short_description = f"Wrenchy warning-light detector {src.stem} (raw PicoDet head)"
    ml.save(str(dst))


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "export" / "coreml"
    out.mkdir(parents=True, exist_ok=True)
    for k in "de":
        convert(ROOT / "export" / f"wl-{k}.onnx", out / f"wl-{k}.mlpackage")
        print("wrote", out / f"wl-{k}.mlpackage")
