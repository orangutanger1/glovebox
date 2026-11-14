// Camera path for the warning-light reader. On since 2026-11-13: the on-phone gate passed (63/65 red, none read as
// milder, 418 ms median, iPhone 13) and the user gave the go. False ships the tap-a-symbol picker only. The dev timing screen
// (app/dev-warnings.tsx) runs the detector regardless, in development builds only.
export const WARNING_CAMERA = true;
// Warm the native detector a few seconds after launch (compile + load, ~10 s of Neural Engine work once per
// install or update, milliseconds after) so the first scan does not pay for it. On while the camera is being
// tested on TestFlight; must be false (or WARNING_CAMERA true) before an App Store build, so users without the
// camera path do not pay for it.
export const WARNING_WARMUP_TESTING = false;
