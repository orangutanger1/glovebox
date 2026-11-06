/**
 * What this repo knows about eas-cli's App Store Connect token lifetime.
 * Read by asc-auth.mjs (preflight), rewritten by patch-eas-jwt.mjs (postinstall).
 */
import { join } from "node:path";

import { ROOT } from "./paths.mjs";

export const EAS_AUTHENTICATE_JS = join(
  ROOT,
  "node_modules/eas-cli/build/credentials/ios/appstore/authenticate.js",
);

/** Group 1 is the lifetime; the match runs to end of line so a previous patch note is replaced too. */
export const JWT_DURATION_PATTERN = /const jwtDurationSeconds = (\d+);[^\n]*/;

/** eas-cli's stock lifetime: exactly Apple's ceiling, leaving no room for skew. */
export const EAS_JWT_SECONDS = 1200;

/** What postinstall patches it to: Apple's own documented example lifetime. */
export const PATCHED_JWT_SECONDS = 600;
