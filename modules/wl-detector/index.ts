import { requireOptionalNativeModule } from "expo-modules-core";

export type NativeView = { rect: [number, number, number, number]; size: number; fill: number; minScore?: number };
export type NativeViewResult = { sx: number; sy: number; dets: number[][] };

type WlDetectorModule = {
  /** Compile (once) and load both detectors; units: "all" | "ane" | "gpu" | "cpu". Returns ms spent. */
  load(units: string): Promise<number>;
  open(uri: string, maxSide: number): Promise<{ handle: number; width: number; height: number; ms: number }>;
  /** Red-blob boxes, flat x0, y0, x1, y1, ... */
  blobs(handle: number): Promise<number[]>;
  /** Per view: per model flat x0, y0, x1, y1, score, cls (detector-input pixels), and the view's scales. */
  run(handle: number, views: NativeView[]): Promise<NativeViewResult[]>;
  close(handle: number): void;
};

/** null in builds without the native module (older binaries, Android, tests). */
export const WlDetector = requireOptionalNativeModule<WlDetectorModule>("WlDetector");
