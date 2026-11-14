import { Directory, File, Paths } from "expo-file-system";

/**
 * Dashboard photos taken for the warning-light reader, kept in the app's documents directory (like glovebox
 * photos, src/documents/photos.ts) and nowhere else. Rows store the file name only.
 *
 * The picker is required lazily: a binary without it must not crash on an OTA.
 */
const DIR = "warnings";

function photoFile(name: string): File {
  return new File(Paths.document, DIR, name);
}

export function warningPhotoUri(name: string): string {
  return photoFile(name).uri;
}

type Picker = typeof import("expo-image-picker");
function picker(): Picker | null {
  try {
    return require("expo-image-picker") as Picker;
  } catch {
    return null;
  }
}

/** One photo from the camera or the library, copied into the warnings directory. null when cancelled or refused. */
export async function takeWarningPhoto(source: "camera" | "library"): Promise<string | null> {
  const p = picker();
  if (!p) return null;
  const permission =
    source === "camera" ? await p.requestCameraPermissionsAsync() : await p.requestMediaLibraryPermissionsAsync();
  if (!permission.granted) return null;
  // full quality: small lit symbols are what the detector has to find
  const options = { mediaTypes: ["images" as const], quality: 1 };
  const result = source === "camera" ? await p.launchCameraAsync(options) : await p.launchImageLibraryAsync(options);
  if (result.canceled || !result.assets?.[0]) return null;
  const name = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}.jpg`;
  const d = new Directory(Paths.document, DIR);
  if (!d.exists) d.create({ idempotent: true });
  new File(result.assets[0].uri).copy(photoFile(name));
  return name;
}

/** Best effort. */
export function deleteWarningPhoto(name: string): void {
  try {
    const f = photoFile(name);
    if (f.exists) f.delete();
  } catch {
    // already gone
  }
}
