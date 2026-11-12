// Camera path for the warning-light reader. Stays false until the on-phone check (Task 7) passes and the user
// gives the go (Task 15); until then the app ships the tap-a-symbol picker only. The dev timing screen
// (app/dev-warnings.tsx) runs the detector regardless, in development builds only.
export const WARNING_CAMERA = false;
