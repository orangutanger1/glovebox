import { useEffect, useState } from "react";
import { ScrollView, Text, Pressable, View, Switch } from "react-native";

/**
 * Tester-only timing check for the warning-light detector (plan Task 7): pick a dashboard photo, run the
 * full frozen policy on the phone, see per-stage milliseconds and what it found. Not user-facing, not
 * translated. Reached by long-pressing the Preferences legend in Settings, or `carmaintenancelog://dev-warnings`.
 *
 * The log and the running job live at module level, so leaving the screen (or the app, while iOS keeps it)
 * does not lose them; coming back shows where it got to.
 */
type Job = { log: string[]; busy: boolean; progress: string; signal: { cancelled: boolean } | null };
const job: Job = { log: [], busy: false, progress: "", signal: null };
const listeners = new Set<() => void>();
const changed = () => listeners.forEach((f) => f());
const say = (s: string) => {
  job.log = [...job.log, s];
  changed();
};

async function run(times: number, coreml: boolean, threads: number) {
  const picker = require("expo-image-picker") as typeof import("expo-image-picker");
  const r = await picker.launchImageLibraryAsync({ mediaTypes: ["images"], quality: 1 });
  if (r.canceled || !r.assets[0]) return;
  job.busy = true;
  job.signal = { cancelled: false };
  job.progress = "loading photo…";
  changed();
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
      const preds = await readPhoto(img, {
        coreml,
        threads,
        timing,
        signal: job.signal,
        onProgress: (d, n) => {
          job.progress = `run ${i + 1}/${times}: view ${d}/${n} · ${((Date.now() - s) / 1000).toFixed(1)} s`;
          changed();
        },
      });
      totals.push(Date.now() - s);
      const found = preds.filter((p) => p.score >= meta.thresholds[meta.classes[p.cls]]);
      say(`run ${i + 1}: ${totals[i]} ms ${JSON.stringify(timing)}`);
      if (i === 0) say(`found: ${found.map((p) => `${meta.classes[p.cls]} ${p.score.toFixed(2)}`).join(", ") || "nothing"}`);
    }
    const sorted = [...totals].sort((a, b) => a - b);
    say(`median ${sorted[Math.floor(sorted.length / 2)]} ms over ${times} (coreml ${coreml}, threads ${threads})`);
  } catch (e) {
    say(`error: ${String(e)}`);
  } finally {
    job.busy = false;
    job.signal = null;
    job.progress = "";
    changed();
  }
}

export default function DevWarnings() {
  const [, tick] = useState(0);
  const [coreml, setCoreml] = useState(false);
  const [threads, setThreads] = useState(2);
  useEffect(() => {
    const f = () => tick((n) => n + 1);
    listeners.add(f);
    return () => void listeners.delete(f);
  }, []);
  const { busy, progress, log } = job;

  return (
    <ScrollView contentContainerStyle={{ padding: 16, paddingTop: 64, gap: 12 }}>
      <Text style={{ fontSize: 20, fontWeight: "600" }}>Warning-light detector timing</Text>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <Switch value={coreml} onValueChange={setCoreml} disabled={busy} />
        <Text style={{ flex: 1 }}>Core ML execution provider</Text>
      </View>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <Text>CPU threads</Text>
        {[1, 2, 4, 6].map((n) => (
          <Pressable
            key={n}
            disabled={busy}
            onPress={() => setThreads(n)}
            style={{ paddingVertical: 6, paddingHorizontal: 12, borderRadius: 6, backgroundColor: threads === n ? "#2a6" : "#ddd" }}
          >
            <Text style={{ color: threads === n ? "white" : "black" }}>{n}</Text>
          </Pressable>
        ))}
      </View>
      {[1, 5].map((n) => (
        <Pressable key={n} disabled={busy} onPress={() => void run(n, coreml, threads)} style={{ padding: 12, backgroundColor: busy ? "#999" : "#2a6", borderRadius: 8 }}>
          <Text style={{ color: "white", textAlign: "center" }}>{`Pick photo, run ${n}x`}</Text>
        </Pressable>
      ))}
      {busy ? (
        <View style={{ gap: 8 }}>
          <Text style={{ fontFamily: "Menlo", fontSize: 12 }}>{progress}</Text>
          <Pressable
            onPress={() => {
              if (job.signal) job.signal.cancelled = true;
            }}
            style={{ padding: 10, borderRadius: 8, borderWidth: 1, borderColor: "#c33" }}
          >
            <Text style={{ color: "#c33", textAlign: "center" }}>Cancel</Text>
          </Pressable>
        </View>
      ) : null}
      {log.length && !busy ? (
        <Pressable
          onPress={() => {
            job.log = [];
            changed();
          }}
        >
          <Text style={{ color: "#888" }}>Clear log</Text>
        </Pressable>
      ) : null}
      {log.map((l, i) => (
        <Text key={i} selectable style={{ fontFamily: "Menlo", fontSize: 12 }}>
          {l}
        </Text>
      ))}
    </ScrollView>
  );
}
