/**
 * The two links App Review expects under every subscription button
 * (Guideline 3.1.2). The RevenueCat sheet drew them from its dashboard
 * config; the app draws its own paywall now, so it carries them itself.
 *
 * Terms is Apple's standard EULA, which is what the app has always shipped
 * under (no custom EULA is set in App Store Connect). Privacy is the site's
 * policy, the one `ship.config.json` publishes to the store listing. It was a
 * revision-pinned gist until 2026-10-25, and the pinned revision still said
 * "Glovebox" and "no analytics SDK", which stopped being true long ago.
 */
export const TERMS_URL = "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/";
export const PRIVACY_URL = "https://wrenchyapp.com/privacy/";
