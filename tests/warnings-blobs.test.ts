import golden from "./fixtures/warnings-blobs.json";
import { redBlobs } from "../src/warnings/blobs";

// Golden cases from ml/warning-lights/tools/golden_blobs.py (wl.proposals.red_blobs, the code the gate used).

const key = (b: number[]) => b.map((v) => v.toFixed(2)).join(",");

test.each(golden.map((c) => [c.name, c] as const))("redBlobs matches Python on %s", (_n, c) => {
  const rgb = Uint8Array.from(Buffer.from(c.rgb, "base64"));
  const got = redBlobs(rgb, c.width, c.height, 3);
  expect(got.map(key).sort()).toEqual(c.blobs.map(key).sort());
});
