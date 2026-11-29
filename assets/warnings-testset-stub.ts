// What store builds and OTAs get for assets/warnings-testset (see metro.config.js): no photos.
// Bundle with WL_TESTSET=1 to get the real set.
import type * as Real from "./warnings-testset";

export const TESTSET: typeof Real.TESTSET = { sets: [], photos: [] };
export const TESTSET_ASSETS: number[] = [];
