import golden from "./fixtures/warnings-decode.json";
import { decodeHead } from "../src/warnings/decode";
import meta from "../src/warnings/model.json";

// Raw outputs of the real model on a real crop; expected detections from ml/warning-lights/wl/export.py
// (tools/golden_decode.py), the decoder the gate was reproduced with.

test("decodeHead + NMS match the Python decoder on real model outputs", () => {
  const outs = golden.outputs.map((o) => {
    const b = Buffer.from(o.data, "base64");
    return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
  });
  const got = decodeHead(outs, golden.size, meta.classes.length);
  expect(got).toHaveLength(golden.dets.length);
  got.forEach((d, i) => {
    const e = golden.dets[i];
    expect(d.cls).toBe(e.cls);
    expect(d.score).toBeCloseTo(e.score, 5);
    d.rect.forEach((v, j) => expect(v).toBeCloseTo(e.box[j], 2));
  });
});
