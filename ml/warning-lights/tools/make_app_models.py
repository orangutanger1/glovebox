"""No longer used by the app (2026-11-28: Core ML only, assets/models/ removed); kept for reference.

Build the on-device ONNX files the app shipped (assets/models/), so every per-pixel step runs in onnxruntime's
native code instead of JavaScript (Hermes interprets JS; the JS port of these steps took ~30 s+ per photo on a phone).

wl-{d,e}.onnx (app): the detector with its input preparation in front, one run per view.
  inputs  rgba  uint8 [H, W, 4]   the photo (or a slice around the view), straight from the JPEG decoder
          fill  uint8 [1]         value of canvas pixels outside the photo (zoom-out view), else anything
          xi    int32 [rw*4]      column taps into rgba with one extra fill column at index W (OpenCV INTER_CUBIC,
          xw    float [rw, 4, 1]  half-pixel centres, A = -0.75, clamped inside the view; see pixels.ts cubicTaps)
          yi    int32 [rh*4]      row taps, extra fill row at index H
          yw    float [rh, 4, 1, 1]
          size  int32 [1]         S: pad bottom/right to S x S with 114
  then round + clip to 8 bits, ImageNet normalise, CHW, and the detector's raw head (same outputs as before).

wl-blobs.onnx: the red-blob mask of wl/proposals.py red_blobs (8-bit HSV as OpenCV computes it, 31 x 31 box blur
  with reflect-101 border, dilate / close); connected components stay in JS.
  inputs  rgba uint8 [H, W, 4]   ->   mask uint8 [H, W]

  .venv/bin/python tools/make_app_models.py      (reads export/wl-{d,e}.onnx, writes ../../assets/models/)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto as T, compose, helper as h, numpy_helper as nh

ROOT = Path(__file__).resolve().parents[1]
APP_MODELS = ROOT.parents[1] / "assets" / "models"
OPSET = 14
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def const(name: str, arr) -> onnx.NodeProto:
    return h.make_node("Constant", [], [name], value=nh.from_array(np.asarray(arr), name))


def pre_graph(out_name: str) -> onnx.GraphProto:
    n = [
        # one fill row (bottom) and one fill column (right): out-of-photo taps point at them
        const("fill_pads", np.array([0, 0, 0, 1, 1, 0], np.int64)),
        const("c_s0", np.array([0], np.int64)),
        const("c_s3", np.array([3], np.int64)),
        const("c_ax2", np.array([2], np.int64)),
        h.make_node("Slice", ["rgba", "c_s0", "c_s3", "c_ax2"], ["rgb8"]),  # drop alpha before anything grows
        h.make_node("Pad", ["rgb8", "fill_pads", "fill"], ["padded"], mode="constant"),
        h.make_node("Gather", ["padded", "xi"], ["gx"], axis=1),  # [H+1, rw*4, 3] uint8
        h.make_node("Cast", ["gx"], ["gxf"], to=T.FLOAT),
        const("c_shape_x", np.array([0, -1, 4, 3], np.int64)),
        h.make_node("Reshape", ["gxf", "c_shape_x"], ["gx4"]),  # [H+1, rw, 4 taps, 3 ch]
        h.make_node("Mul", ["gx4", "xw"], ["gxw"]),
        h.make_node("ReduceSum", ["gxw", "c_ax2"], ["hpass"], keepdims=0),  # [H+1, rw, 3]
        h.make_node("Gather", ["hpass", "yi"], ["gy"], axis=0),  # [rh*4, rw, 3]
        h.make_node("Shape", ["gy"], ["gy_shape"]),
        const("c_d1", np.array([1], np.int64)),
        const("c_d2", np.array([2], np.int64)),
        h.make_node("Slice", ["gy_shape", "c_d1", "c_d2"], ["gy_rw"]),
        const("c_m1_4", np.array([-1, 4], np.int64)),
        const("c_3", np.array([3], np.int64)),
        h.make_node("Concat", ["c_m1_4", "gy_rw", "c_3"], ["c_shape_y"], axis=0),
        h.make_node("Reshape", ["gy", "c_shape_y"], ["gy4"]),  # [rh, 4 taps, rw, 3]
        h.make_node("Mul", ["gy4", "yw"], ["gyw"]),
        const("c_ax1", np.array([1], np.int64)),
        h.make_node("ReduceSum", ["gyw", "c_ax1"], ["vpass"], keepdims=0),  # [rh, rw, 3]
        h.make_node("Round", ["vpass"], ["rnd"]),
        const("c_0", np.array(0, np.float32)),
        const("c_255", np.array(255, np.float32)),
        h.make_node("Clip", ["rnd", "c_0", "c_255"], ["q"]),
        h.make_node("Transpose", ["q"], ["chw"], perm=[2, 0, 1]),
        # pads = [0, 0, 0, 0, S - rh, S - rw], S from the int32 `size` input (no int64 inputs: Hermes BigInt64Array)
        h.make_node("Shape", ["chw"], ["chw_shape"]),
        const("c_d3", np.array([3], np.int64)),
        h.make_node("Slice", ["chw_shape", "c_d1", "c_d3"], ["rhrw"]),
        h.make_node("Cast", ["size"], ["size64"], to=T.INT64),
        h.make_node("Sub", ["size64", "rhrw"], ["pad_hi"]),
        const("c_pad_lo", np.array([0, 0, 0, 0], np.int64)),
        h.make_node("Concat", ["c_pad_lo", "pad_hi"], ["pads"], axis=0),
        const("c_114", np.array(114, np.float32)),
        h.make_node("Pad", ["chw", "pads", "c_114"], ["sq"], mode="constant"),
        const("c_scale", (1 / (255 * STD)).reshape(3, 1, 1).astype(np.float32)),
        const("c_bias", (-MEAN / STD).reshape(3, 1, 1).astype(np.float32)),
        h.make_node("Mul", ["sq", "c_scale"], ["sc"]),
        h.make_node("Add", ["sc", "c_bias"], ["nrm"]),
        h.make_node("Unsqueeze", ["nrm", "c_s0"], [out_name]),
    ]
    inputs = [
        h.make_tensor_value_info("rgba", T.UINT8, ["H", "W", 4]),
        h.make_tensor_value_info("fill", T.UINT8, [1]),
        h.make_tensor_value_info("xi", T.INT32, ["XT"]),
        h.make_tensor_value_info("xw", T.FLOAT, ["RW", 4, 1]),
        h.make_tensor_value_info("yi", T.INT32, ["YT"]),
        h.make_tensor_value_info("yw", T.FLOAT, ["RH", 4, 1, 1]),
        h.make_tensor_value_info("size", T.INT32, [1]),
    ]
    # Pad's constant_value must be a scalar
    n.insert(0, const("c_fill_shape", np.array([], np.int64)))
    n.insert(1, h.make_node("Reshape", ["fill", "c_fill_shape"], ["fill_s"]))
    for node in n:
        if node.op_type == "Pad" and node.input[0] == "rgba":
            node.input[2] = "fill_s"
    return h.make_graph(n, "pre", inputs, [h.make_tensor_value_info(out_name, T.FLOAT, [1, 3, "S", "S"])])


STRIDES = (8, 16, 32, 64)
REG_MAX = 7
NMS = {"score_threshold": 0.025, "nms_top_k": 1000, "keep_top_k": 100, "nms_threshold": 0.6}  # wl/export.py NMS


def post_nodes(p: str, outs: list[str], n_cls: int) -> list[onnx.NodeProto]:
    """wl/export.py decode + multiclass_nms in the graph: raw head -> `{p}dets` [k, 6] = x0, y0, x1, y1 (input px),
    score, class; k <= keep_top_k, best first. Uses the int32 `size` input for the anchor grids."""
    q = lambda n: p + n  # noqa: E731
    n = [
        h.make_node("Cast", ["size"], [q("S")], to=T.INT64),
        const(q("bins"), np.arange(REG_MAX + 1, dtype=np.float32).reshape(REG_MAX + 1, 1)),
        const(q("sign"), np.array([-1, -1, 1, 1], np.float32)),
        const(q("r_shape"), np.array([-1, 4, REG_MAX + 1], np.int64)),
        const(q("d_shape"), np.array([-1, 4], np.int64)),
        const(q("s_shape"), np.array([-1, n_cls], np.int64)),
        const(q("flat"), np.array([-1], np.int64)),
        const(q("zero"), np.array(0, np.int64)),
        const(q("one"), np.array(1, np.int64)),
        const(q("ax0"), np.array([0], np.int64)),
        const(q("ax1"), np.array([1], np.int64)),
        const(q("half"), np.array(0.5, np.float32)),
    ]
    boxes, scores = [], []
    for i, st in enumerate(STRIDES):
        k = f"{p}s{st}_"
        cls, reg = outs[i], outs[len(STRIDES) + i]
        n += [
            h.make_node("Reshape", [reg, q("r_shape")], [k + "r"]),
            h.make_node("Softmax", [k + "r"], [k + "sm"], axis=-1),
            h.make_node("MatMul", [k + "sm", q("bins")], [k + "d3"]),
            h.make_node("Reshape", [k + "d3", q("d_shape")], [k + "d"]),  # [HW, 4]
            # anchors at cell centres of a ceil(S / st) square grid
            const(k + "stm1", np.array([st - 1], np.int64)),
            const(k + "st", np.array([st], np.int64)),
            h.make_node("Add", [q("S"), k + "stm1"], [k + "sp"]),
            h.make_node("Div", [k + "sp", k + "st"], [k + "g1"]),
            h.make_node("Squeeze", [k + "g1", q("ax0")], [k + "g"]),
            h.make_node("Range", [q("zero"), k + "g", q("one")], [k + "rng"]),
            h.make_node("Cast", [k + "rng"], [k + "rf"], to=T.FLOAT),
            h.make_node("Add", [k + "rf", q("half")], [k + "c"]),
            h.make_node("Concat", [k + "g1", k + "g1"], [k + "gg"], axis=0),
            h.make_node("Unsqueeze", [k + "c", q("ax0")], [k + "row"]),
            h.make_node("Unsqueeze", [k + "c", q("ax1")], [k + "col"]),
            h.make_node("Expand", [k + "row", k + "gg"], [k + "axg"]),
            h.make_node("Expand", [k + "col", k + "gg"], [k + "ayg"]),
            h.make_node("Reshape", [k + "axg", q("flat")], [k + "ax"]),
            h.make_node("Reshape", [k + "ayg", q("flat")], [k + "ay"]),
            h.make_node("Unsqueeze", [k + "ax", q("ax1")], [k + "ax2"]),
            h.make_node("Unsqueeze", [k + "ay", q("ax1")], [k + "ay2"]),
            h.make_node("Concat", [k + "ax2", k + "ay2", k + "ax2", k + "ay2"], [k + "anc"], axis=1),
            h.make_node("Mul", [k + "d", q("sign")], [k + "ds"]),
            h.make_node("Add", [k + "anc", k + "ds"], [k + "bc"]),
            const(k + "stf", np.array(st, np.float32)),
            h.make_node("Mul", [k + "bc", k + "stf"], [k + "box"]),
            h.make_node("Reshape", [cls, q("s_shape")], [k + "sc"]),
        ]
        boxes.append(k + "box")
        scores.append(k + "sc")
    n += [
        h.make_node("Concat", boxes, [q("boxes")], axis=0),  # [N, 4]
        h.make_node("Concat", scores, [q("scores")], axis=0),  # [N, C]
        h.make_node("Unsqueeze", [q("boxes"), q("ax0")], [q("boxes_b")]),
        h.make_node("Transpose", [q("scores")], [q("scores_t")], perm=[1, 0]),
        h.make_node("Unsqueeze", [q("scores_t"), q("ax0")], [q("scores_b")]),  # [1, C, N]
        const(q("max_out"), np.array([NMS["nms_top_k"]], np.int64)),
        const(q("iou"), np.array([NMS["nms_threshold"]], np.float32)),
        const(q("thr"), np.array([NMS["score_threshold"]], np.float32)),
        h.make_node("NonMaxSuppression", [q("boxes_b"), q("scores_b"), q("max_out"), q("iou"), q("thr")], [q("sel")]),
        h.make_node("GatherND", [q("scores_b"), q("sel")], [q("sel_sc")]),  # [K]
        h.make_node("Shape", [q("sel_sc")], [q("K")]),
        const(q("keep"), np.array([NMS["keep_top_k"]], np.int64)),
        h.make_node("Min", [q("K"), q("keep")], [q("k")]),
        h.make_node("TopK", [q("sel_sc"), q("k")], [q("top_sc"), q("top_i")], axis=0, largest=1, sorted=1),
        h.make_node("Gather", [q("sel"), q("top_i")], [q("top_sel")], axis=0),  # [k, 3]
        const(q("c1"), np.array([1], np.int64)),
        const(q("c2"), np.array([2], np.int64)),
        const(q("c3"), np.array([3], np.int64)),
        h.make_node("Slice", [q("top_sel"), q("c1"), q("c2"), q("ax1")], [q("top_cls")]),  # [k, 1]
        h.make_node("Slice", [q("top_sel"), q("c2"), q("c3"), q("ax1")], [q("top_box_i2")]),
        h.make_node("Reshape", [q("top_box_i2"), q("flat")], [q("top_box_i")]),
        h.make_node("Gather", [q("boxes"), q("top_box_i")], [q("top_box")], axis=0),  # [k, 4]
        h.make_node("Unsqueeze", [q("top_sc"), q("ax1")], [q("top_sc2")]),
        h.make_node("Cast", [q("top_cls")], [q("top_clsf")], to=T.FLOAT),
        h.make_node("Concat", [q("top_box"), q("top_sc2"), q("top_clsf")], [q("dets")], axis=1),
    ]
    return n


def app_detector(srcs: list[Path], dst: Path) -> None:
    """One graph: input preparation once, then every detector in `srcs`, each with decode + NMS; outputs dets_<k>."""
    pre = h.make_model(pre_graph("pre_out"), opset_imports=[h.make_opsetid("", OPSET)])
    pre = compose.add_prefix(pre, "pre_")
    rename = {f"pre_{k}": k for k in ["rgba", "fill", "xi", "xw", "yi", "yw", "size"]}
    g = pre.graph
    for node in g.node:
        node.input[:] = [rename.get(i, i) for i in node.input]
    for i in g.input:
        i.name = rename.get(i.name, i.name)
    nodes, inits, outputs = list(g.node), list(g.initializer), []
    for src in srcs:
        k = src.stem.split("-")[-1]  # d / e
        det = compose.add_prefix(onnx.load(str(src)), f"{k}_")
        det_in = det.graph.input[0].name
        for node in det.graph.node:
            node.input[:] = ["pre_pre_out" if i == det_in else i for i in node.input]
        nodes += list(det.graph.node)
        inits += list(det.graph.initializer)
        n_cls = det.graph.output[0].type.tensor_type.shape.dim[2].dim_value
        nodes += post_nodes(f"{k}_", [o.name for o in det.graph.output], n_cls)
        outputs.append(h.make_tensor_value_info(f"{k}_dets", T.FLOAT, ["K", 6]))
    graph = h.make_graph(nodes, "wl", list(g.input), outputs, initializer=inits)
    m = h.make_model(graph, opset_imports=[h.make_opsetid("", OPSET)])
    m.ir_version = 7
    onnx.checker.check_model(m)
    onnx.save(m, str(dst))


# OpenCV 8-bit RGB->HSV tables (fixed point, 12 bits), as in src/warnings/blobs.ts
SHIFT = 12
SDIV = np.array([round((255 << SHIFT) / i) if i else 0 for i in range(256)], np.int32)
HDIV = np.array([round((180 << SHIFT) / (6 * i)) if i else 0 for i in range(256)], np.int32)


def blobs_graph() -> onnx.GraphProto:
    def ii(name, v):
        return const(name, np.array(v, np.int32))

    def ax(name, v):
        return const(name, np.array(v, np.int64))

    n = [
        ax("c0", [0]), ax("c1", [1]), ax("c2", [2]), ax("c3", [3]), ax("cax", [2]),
        h.make_node("Cast", ["rgba"], ["px"], to=T.INT32),
        h.make_node("Slice", ["px", "c0", "c1", "cax"], ["r3"]),
        h.make_node("Slice", ["px", "c1", "c2", "cax"], ["g3"]),
        h.make_node("Slice", ["px", "c2", "c3", "cax"], ["b3"]),
        h.make_node("Squeeze", ["r3", "cax"], ["r"]),
        h.make_node("Squeeze", ["g3", "cax"], ["g"]),
        h.make_node("Squeeze", ["b3", "cax"], ["b"]),
        h.make_node("Max", ["r", "g", "b"], ["v"]),
        h.make_node("Min", ["r", "g", "b"], ["mn"]),
        h.make_node("Sub", ["v", "mn"], ["diff"]),
        # h = v==r ? g-b : v==g ? b-r+2d : r-g+4d
        h.make_node("Sub", ["g", "b"], ["h_r"]),
        ii("k2", 2), ii("k4", 4),
        h.make_node("Mul", ["diff", "k2"], ["d2"]),
        h.make_node("Mul", ["diff", "k4"], ["d4"]),
        h.make_node("Sub", ["b", "r"], ["br"]),
        h.make_node("Add", ["br", "d2"], ["h_g"]),
        h.make_node("Sub", ["r", "g"], ["rg"]),
        h.make_node("Add", ["rg", "d4"], ["h_b"]),
        h.make_node("Equal", ["v", "r"], ["is_r"]),
        h.make_node("Equal", ["v", "g"], ["is_g"]),
        h.make_node("Where", ["is_g", "h_g", "h_b"], ["h_gb"]),
        h.make_node("Where", ["is_r", "h_r", "h_gb"], ["h0"]),
        const("hdiv", HDIV), const("sdiv", SDIV),
        h.make_node("Gather", ["hdiv", "diff"], ["hd"], axis=0),
        h.make_node("Mul", ["h0", "hd"], ["hm"]),
        ii("half", 1 << (SHIFT - 1)), ii("one", 1 << SHIFT), ii("k180", 180),
        h.make_node("Add", ["hm", "half"], ["hh"]),
        # floor division by 4096 (>> 12): (a - mod(a, b)) / b, Mod with fmod=0 takes the divisor's sign
        h.make_node("Mod", ["hh", "one"], ["hmod"], fmod=0),
        h.make_node("Sub", ["hh", "hmod"], ["hfl"]),
        h.make_node("Div", ["hfl", "one"], ["h1"]),
        ii("z", 0),
        h.make_node("Less", ["h1", "z"], ["hneg"]),
        h.make_node("Add", ["h1", "k180"], ["h1p"]),
        h.make_node("Where", ["hneg", "h1p", "h1"], ["H"]),
        h.make_node("Gather", ["sdiv", "v"], ["sd"], axis=0),
        h.make_node("Mul", ["diff", "sd"], ["sm"]),
        h.make_node("Add", ["sm", "half"], ["sh"]),
        h.make_node("Div", ["sh", "one"], ["S"]),  # non-negative, so truncation == floor
        # thresholds
        ii("k22", 22), ii("k160", 160), ii("k90", 90), ii("k110", 110), ii("k200", 200),
        h.make_node("Greater", ["H", "k22"], ["h_gt22"]),
        h.make_node("Not", ["h_gt22"], ["h_le22"]),
        h.make_node("Less", ["H", "k160"], ["h_lt160"]),
        h.make_node("Not", ["h_lt160"], ["h_ge160"]),
        h.make_node("Or", ["h_le22", "h_ge160"], ["hue_ok"]),
        h.make_node("Less", ["S", "k90"], ["s_lt90"]),
        h.make_node("Not", ["s_lt90"], ["s_ge90"]),
        h.make_node("Less", ["v", "k110"], ["v_lt110"]),
        h.make_node("Not", ["v_lt110"], ["v_ge110"]),
        h.make_node("And", ["hue_ok", "s_ge90"], ["red0"]),
        h.make_node("And", ["red0", "v_ge110"], ["red"]),
        # cv2.blur(V, 31x31), reflect-101 border, rounded: exact integer sums via separable ones-convolutions
        h.make_node("Cast", ["v"], ["vf"], to=T.FLOAT),
        h.make_node("Unsqueeze", ["vf", "c0"], ["vf3"]),
        h.make_node("Unsqueeze", ["vf3", "c0"], ["vf4"]),  # [1, 1, H, W]
        ax("blur_pads", [0, 0, 15, 15, 0, 0, 15, 15]),
        h.make_node("Pad", ["vf4", "blur_pads"], ["vpad"], mode="reflect"),
        const("k_row", np.ones((1, 1, 1, 31), np.float32)),
        const("k_col", np.ones((1, 1, 31, 1), np.float32)),
        h.make_node("Conv", ["vpad", "k_row"], ["sum_r"]),
        h.make_node("Conv", ["sum_r", "k_col"], ["sum_rc"]),
        const("inv961", np.array(961, np.float32)),
        h.make_node("Div", ["sum_rc", "inv961"], ["avg"]),
        h.make_node("Round", ["avg"], ["blur4"]),
        h.make_node("Sub", ["vf4", "blur4"], ["lit_d"]),
        const("f25", np.array(25, np.float32)),
        h.make_node("Greater", ["lit_d", "f25"], ["lit4"]),
        h.make_node("Squeeze", ["lit4", "c0"], ["lit3"]),
        h.make_node("Squeeze", ["lit3", "c0"], ["lit"]),
        h.make_node("And", ["red", "lit"], ["m0b"]),
        h.make_node("Less", ["S", "k90"], ["w_s"]),
        h.make_node("Greater", ["v", "k200"], ["w_v"]),
        h.make_node("And", ["w_s", "w_v"], ["white"]),
        # morphology on [1, 1, H, W] float masks; MaxPool ignores padding (OpenCV's dilate border)
        h.make_node("Cast", ["m0b"], ["m0f"], to=T.FLOAT),
        h.make_node("Unsqueeze", ["m0f", "c0"], ["m0_3"]),
        h.make_node("Unsqueeze", ["m0_3", "c0"], ["m0"]),
        h.make_node("MaxPool", ["m0"], ["m1"], kernel_shape=[5, 5], pads=[2, 2, 2, 2]),  # 3x3 dilate x2
        h.make_node("MaxPool", ["m1"], ["near"], kernel_shape=[7, 7], pads=[3, 3, 3, 3]),
        h.make_node("Cast", ["white"], ["wf"], to=T.FLOAT),
        h.make_node("Mul", ["near", "wf"], ["wn"]),  # broadcast [H, W] over [1, 1, H, W]
        h.make_node("Max", ["m1", "wn"], ["m2"]),
        h.make_node("MaxPool", ["m2"], ["m3"], kernel_shape=[5, 5], pads=[2, 2, 2, 2]),  # close: dilate
        const("neg1", np.array(-1, np.float32)),
        h.make_node("Mul", ["m3", "neg1"], ["m3n"]),
        h.make_node("MaxPool", ["m3n"], ["m4n"], kernel_shape=[5, 5], pads=[2, 2, 2, 2]),  # then erode
        h.make_node("Mul", ["m4n", "neg1"], ["m4"]),
        h.make_node("Squeeze", ["m4", "c0"], ["m4_3"]),
        h.make_node("Squeeze", ["m4_3", "c0"], ["m4_2"]),
        h.make_node("Cast", ["m4_2"], ["mask"], to=T.UINT8),
    ]
    return h.make_graph(
        n, "blobs", [h.make_tensor_value_info("rgba", T.UINT8, ["H", "W", 4])],
        [h.make_tensor_value_info("mask", T.UINT8, ["H", "W"])],
    )


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else APP_MODELS
    out.mkdir(parents=True, exist_ok=True)
    app_detector([ROOT / "export" / f"wl-{k}.onnx" for k in "de"], out / "wl.onnx")
    m = h.make_model(blobs_graph(), opset_imports=[h.make_opsetid("", OPSET)])
    m.ir_version = 7
    onnx.checker.check_model(m)
    onnx.save(m, str(out / "wl-blobs.onnx"))
    print("wrote", sorted(p.name for p in out.glob("*.onnx")))


if __name__ == "__main__":
    main()
