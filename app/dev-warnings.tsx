import { useState } from "react";
import { ScrollView, Text, Pressable, View, Switch } from "react-native";
import { Redirect } from "expo-router";

/**
 * Development-only timing check for the warning-light detector (plan Task 7): pick a dashboard photo, run the
 * full frozen policy on the phone, see per-stage milliseconds and what it found. Not user-facing, not
 * translated; release builds redirect home. Open with the dev scheme, path `/dev-warnings`.
 */
export default function DevWarnings() {
  const [log, setLog] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [coreml, setCoreml] = useState(true);
  if (!__DEV__) return <Redirect href="/" />;

  const say = (s: string) => setLog((l) => [...l, s]);

  async function run(times: number) {
    const picker = require("expo-image-picker") as typeof import("expo-image-picker");
    const r = await picker.launchImageLibraryAsync({ mediaTypes: ["images"], quality: 1 });
    if (r.canceled || !r.assets[0]) return;
    setBusy(true);
    try {
      const { loadImage, readPhoto } = require("../src/warnings/detect") as typeof import("../src/warnings/detect");
      const meta = require("../src/warnings/model.json");
      const t0 = Date.now();
      const img = await loadImage(r.assets[0].uri);
      say(`photo ${img.width}x${img.height}, load+decode ${Date.now() - t0} ms`);
      const totals: number[] = [];
      for (let i = 0; i < times; i++) {
        const timing: Record<string, number> = {};
        const s = Date.now();
        const preds = await readPhoto(img, { coreml, timing });
        totals.push(Date.now() - s);
        const found = preds.filter((p) => p.score >= meta.thresholds[meta.classes[p.cls]]);
        say(`run ${i + 1}: ${totals[i]} ms ${JSON.stringify(timing)}`);
        if (i === 0) say(`found: ${found.map((p) => `${meta.classes[p.cls]} ${p.score.toFixed(2)}`).join(", ") || "nothing"}`);
      }
      const sorted = [...totals].sort((a, b) => a - b);
      say(`median ${sorted[Math.floor(sorted.length / 2)]} ms over ${times} (coreml ${coreml})`);
    } catch (e) {
      say(`error: ${String(e)}`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <ScrollView contentContainerStyle={{ padding: 16, paddingTop: 64, gap: 12 }}>
      <Text style={{ fontSize: 20, fontWeight: "600" }}>Warning-light detector timing</Text>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <Switch value={coreml} onValueChange={setCoreml} disabled={busy} />
        <Text>Core ML execution provider (restart app to switch)</Text>
      </View>
      {[1, 5].map((n) => (
        <Pressable key={n} disabled={busy} onPress={() => void run(n)} style={{ padding: 12, backgroundColor: busy ? "#999" : "#2a6", borderRadius: 8 }}>
          <Text style={{ color: "white", textAlign: "center" }}>{busy ? "Running…" : `Pick photo, run ${n}x`}</Text>
        </Pressable>
      ))}
      {log.map((l, i) => (
        <Text key={i} selectable style={{ fontFamily: "Menlo", fontSize: 12 }}>
          {l}
        </Text>
      ))}
    </ScrollView>
  );
}
