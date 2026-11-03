# App Store screenshots v4

Real app UI, rendered on the web, composed in Figma (page "App Store Screenshots v4").

1. Harness: a throwaway `git worktree` of the app, run with `npx expo start --web --port 8088`.
   Copy `harness/shims/`, `harness/metro.config.js`, `harness/index.js`, `harness/_layout.tsx`
   (to `app/_layout.tsx`), apply `harness/app-patches.diff`, and install `react-dom`,
   `react-native-web`, `@expo/metro-runtime` and `sql.js@1.10.3`. In `node_modules/react-native-safe-area-context`,
   the web provider's insets are replaced with `globalThis.__INSET_TOP ?? 62` / `__INSET_BOTTOM ?? 34`.
   `?loc=<store locale>&arm=a|b` seeds the demo garage (a = light A v2, b = dark classic).
2. Capture: `python3 capture2.py <locale> <a|b> v4caps/<locale>/<arm>` (Playwright; `shot.py` holds the
   font injection: SF Pro from Apple's SF-Pro.dmg in `public/fonts/`, Noto Sans JP/KR).
3. Serve: `python3 srv.py recv .` (GET /f/<path> for the plugin, PUT for exports, port 9232).
4. Figma: in the plugin, `(0,eval)(await (await fetch('http://localhost:9232/f/fig/build.js')).text())`,
   then `V4.run(locale, strings, {device: 'phone'|'ipad', export: 'v4b'})`. The bridge times out at 32 s,
   so loop over locales fire-and-forget and watch the exported files.
5. `python3 finalize.py` flattens alpha and writes `store/screenshots-v4/<locale>/<skin>/<device>/0N.png`.

Headlines: `strings.json` (16 locales; `f4us` only for en-US, where recalls exist).
