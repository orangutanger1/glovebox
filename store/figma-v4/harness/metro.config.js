const { getDefaultConfig } = require("expo/metro-config");
const path = require("path");
const config = getDefaultConfig(__dirname);
const S = (f) => path.join(__dirname, "shims", f);
const MAP = {
  "expo-sqlite": S("expo-sqlite.js"),
  "expo-file-system": S("expo-file-system.js"),
};
const EMPTY = [/^react-native-purchases/, /^posthog-react-native/, /^@sentry\/react-native/, /^expo-notifications/, /^expo-quick-actions/, /^expo-widgets/, /^expo-store-review/, /^expo-updates/, /^@expo\/ui/, /^expo-sharing/, /^expo-image-picker/, /^expo-application/, /^expo-device/];
config.resolver.resolveRequest = (ctx, name, platform) => {
  if (platform === "web") {
    if (MAP[name]) return { type: "sourceFile", filePath: MAP[name] };
    if (EMPTY.some((r) => r.test(name))) return { type: "sourceFile", filePath: S("empty.js") };
  }
  return ctx.resolveRequest(ctx, name, platform);
};
module.exports = config;
