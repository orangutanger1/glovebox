import { deviceRegion } from "../i18n/device";
import { APP_STORE_ID, showsProof } from "./state";

const TIMEOUT_MS = 3000;

/**
 * The App Store rating in the user's storefront, from Apple's public lookup.
 *
 * Read live rather than written into the screen: a hard-coded "4.7 from 2,800"
 * is out of date the day after it ships, and a number nobody can check is the
 * kind of social proof this app does not print (see the onboarding reviews
 * screen). The request carries the app id and a country code, nothing about
 * the user. Null on any failure or slow answer; the screen works without it.
 */
export async function fetchStoreRating(): Promise<{ average: number; count: number } | null> {
  const country = (deviceRegion() ?? "us").toLowerCase();
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(`https://itunes.apple.com/lookup?id=${APP_STORE_ID}&country=${country}`, {
      signal: controller.signal,
    });
    if (!res.ok) return null;
    const body = (await res.json()) as {
      results?: { averageUserRating?: number; userRatingCount?: number }[];
    };
    const app = body.results?.[0];
    const average = Number(app?.averageUserRating);
    const count = Number(app?.userRatingCount);
    if (!Number.isFinite(average) || !Number.isFinite(count)) return null;
    return { average, count };
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

/** The store rating, only when there are enough ratings to show (`showsProof`). */
export async function fetchRatingProof(): Promise<{ average: number; count: number } | null> {
  const rating = await fetchStoreRating();
  return showsProof(rating) ? rating : null;
}
