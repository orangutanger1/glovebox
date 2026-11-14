// Camera path for the warning-light reader. Stays false until the on-phone check (Task 7) passes and the user
// gives the go (Task 15); until then the app ships the tap-a-symbol picker only. The dev timing screen
// (app/dev-warnings.tsx) runs the detector regardless, in development builds only.
export const WARNING_CAMERA = false;
// Warm the native detector a few seconds after launch (compile + load, ~10 s of Neural Engine work once per
// install or update, milliseconds after) so the first scan does not pay for it. On while the camera is being
// tested on TestFlight; must be false (or WARNING_CAMERA true) before an App Store build, so users without the
// camera path do not pay for it.
export const WARNING_WARMUP_TESTING = true;
