// ship reads ship.config.json for the App Store Connect version; Expo builds from app.json. They must agree,
// or a build/submit targets the wrong store version.
import app from "../app.json";
import ship from "../ship.config.json";

test("ship.config.json version matches app.json", () => {
  expect(ship.version).toBe(app.expo.version);
});
