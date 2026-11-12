// Default Expo Metro config, plus .onnx as a bundled asset (warning-light detector models, src/warnings/detect.ts).
const { getDefaultConfig } = require("expo/metro-config");

const config = getDefaultConfig(__dirname);
config.resolver.assetExts.push("onnx");

module.exports = config;
