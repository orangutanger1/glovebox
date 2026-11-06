/**
 * Which code bundle an event came from, read off the `expo-updates` module.
 *
 * Plain CommonJS because the bootstrap entry (index.js) requires it before the
 * app graph exists; the SDK stamps the same five keys through
 * `customAppProperties`, so the two transports segment identically.
 *
 * `updateId` is null for the bundle shipped inside the binary, and a null in
 * PostHog cannot be told apart from a property that was never sent — so the
 * embedded case gets a value of its own.
 *
 * @param {{ updateId: string | null; isEmbeddedLaunch: boolean; channel: string | null; runtimeVersion: string | null; createdAt: Date | null }} Updates
 */
function bundleIdentity(Updates) {
  return {
    ota_update_id: Updates.updateId ?? "embedded",
    ota_is_embedded: Updates.isEmbeddedLaunch,
    ota_channel: Updates.channel,
    ota_runtime_version: Updates.runtimeVersion,
    ota_created_at: Updates.createdAt ? Updates.createdAt.toISOString() : null,
  };
}

module.exports = { bundleIdentity };
