import { base64Bytes } from "../src/warnings/pixels";

describe("base64Bytes", () => {
  it("matches Buffer for every length and byte value", () => {
    for (let len = 0; len < 70; len++) {
      const bytes = Uint8Array.from({ length: len }, (_, i) => (i * 37 + len * 11) & 0xff);
      const b64 = Buffer.from(bytes).toString("base64");
      expect(Array.from(base64Bytes(b64))).toEqual(Array.from(bytes));
      expect(Array.from(base64Bytes(b64.replace(/(.{10})/g, "$1\n")))).toEqual(Array.from(bytes));
    }
  });
});
