import { Directory, File, Paths } from "expo-file-system";
import { CAR_BASE } from "./catalog";
import { CAR_PICTURES } from "./flag";

/**
 * The three layers of one car picture, downloaded once from wrenchyapp.com and
 * kept in the app's documents so the picture works offline afterwards. The
 * request names only the picture (e.g. `civic-g10`); the make, model and year
 * stay on the phone. Nothing is fetched while the feature flag is off.
 */
const LAYERS = ["base", "shade", "gloss"] as const;
type Layer = (typeof LAYERS)[number];
export type LayerUris = Record<Layer, string>;

/** CAR_BASE's last segment. New pictures ship under a new version, never over these. */
const VERSION = CAR_BASE.slice(CAR_BASE.lastIndexOf("/") + 1);

function dir(id: string): Directory {
  return new Directory(Paths.document, "cars", VERSION, id);
}

/** Local URIs when all three layers are already on the phone. */
export function localLayers(id: string): LayerUris | null {
  const d = dir(id);
  const files = LAYERS.map((l) => new File(d, `${l}.webp`));
  if (!files.every((f) => f.exists && f.size > 0)) return null;
  return { base: files[0].uri, shade: files[1].uri, gloss: files[2].uri };
}

const inFlight = new Map<string, Promise<LayerUris | null>>();

/**
 * The picture's layers, downloading any that are missing. Null when the flag
 * is off or the download fails (offline): the caller draws no picture and
 * tries again next time. A half-finished set is removed so it is never drawn.
 */
export function carLayers(id: string): Promise<LayerUris | null> {
  if (!CAR_PICTURES) return Promise.resolve(null);
  const have = localLayers(id);
  if (have) return Promise.resolve(have);
  const running = inFlight.get(id);
  if (running) return running;
  const job = (async () => {
    const d = dir(id);
    try {
      d.create({ intermediates: true, idempotent: true });
      for (const l of LAYERS) {
        const f = new File(d, `${l}.webp`);
        if (f.exists && f.size > 0) continue;
        if (f.exists) f.delete();
        await File.downloadFileAsync(`${CAR_BASE}/${id}/${l}.webp`, f);
      }
      return localLayers(id);
    } catch {
      try {
        if (d.exists) d.delete();
      } catch {}
      return null;
    } finally {
      inFlight.delete(id);
    }
  })();
  inFlight.set(id, job);
  return job;
}
