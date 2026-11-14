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

type Settings = { engine: "native" | "ort"; units: string; coreml: boolean; threads: number };

async function run(times: number, cfg: Settings) {
  const picker = require("expo-image-picker") as typeof import("expo-image-picker");
  const r = await picker.launchImageLibraryAsync({ mediaTypes: ["images"], quality: 1 });
  if (r.canceled || !r.assets[0]) return;
  job.busy = true;
  job.signal = { cancelled: false };
  job.progress = "loading…";
  changed();
  const label = cfg.engine === "native" ? `Core ML ${cfg.units}` : `onnxruntime coreml=${cfg.coreml} threads=${cfg.threads}`;
  try {
    const { readPhotoUri } = require("../src/warnings/detect") as typeof import("../src/warnings/detect");
    const meta = require("../src/warnings/model.json");
    const totals: number[] = [];
    for (let i = 0; i < times; i++) {
      const timing: Record<string, number> = {};
      const s = Date.now();
      const { width, height, preds } = await readPhotoUri(r.assets[0].uri, {
        ...cfg,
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
      if (i === 0) {
        say(`photo ${width}x${height}`);
        say(`found: ${found.map((p) => `${meta.classes[p.cls]} ${p.score.toFixed(2)}`).join(", ") || "nothing"}`);
      }
    }
    const sorted = [...totals].sort((a, b) => a - b);
    say(`median ${sorted[Math.floor(sorted.length / 2)]} ms over ${times} (${label})`);
  } catch (e) {
    say(`error (${label}): ${String(e)}`);
  } finally {
    job.busy = false;
    job.signal = null;
    job.progress = "";
    changed();
  }
}

function Choice<T extends string | number>(p: { label: string; value: T; options: T[]; onChange: (v: T) => void; disabled: boolean }) {
  return (
    <View style={{ flexDirection: "row", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
      <Text>{p.label}</Text>
      {p.options.map((o) => (
        <Pressable
          key={String(o)}
          disabled={p.disabled}
          onPress={() => p.onChange(o)}
          style={{ paddingVertical: 6, paddingHorizontal: 12, borderRadius: 6, backgroundColor: p.value === o ? "#2a6" : "#ddd" }}
        >
          <Text style={{ color: p.value === o ? "white" : "black" }}>{String(o)}</Text>
        </Pressable>
      ))}
    </View>
  );
}

export default function DevWarnings() {
  const [, tick] = useState(0);
  const { nativeAvailable } = require("../src/warnings/detect") as typeof import("../src/warnings/detect");
  const hasNative = nativeAvailable();
  const [engine, setEngine] = useState<"native" | "ort">(hasNative ? "native" : "ort");
  const [units, setUnits] = useState("all");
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
      <Choice label="Engine" value={engine} options={hasNative ? ["native", "ort"] : ["ort"]} onChange={setEngine} disabled={busy} />
      {engine === "native" ? (
        <Choice label="Core ML units" value={units} options={["all", "ane", "gpu", "cpu"]} onChange={setUnits} disabled={busy} />
      ) : (
        <>
          <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            <Switch value={coreml} onValueChange={setCoreml} disabled={busy} />
            <Text style={{ flex: 1 }}>onnxruntime Core ML provider</Text>
          </View>
          <Choice label="CPU threads" value={threads} options={[1, 2, 4, 6]} onChange={setThreads} disabled={busy} />
        </>
      )}
      {[1, 5].map((n) => (
        <Pressable key={n} disabled={busy} onPress={() => void run(n, { engine, units, coreml, threads })} style={{ padding: 12, backgroundColor: busy ? "#999" : "#2a6", borderRadius: 8 }}>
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
