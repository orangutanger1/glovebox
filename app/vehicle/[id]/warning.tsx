import { useEffect, useMemo, useRef, useState } from "react";
import { ActivityIndicator, Text, View } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Screen } from "../../../src/design/Screen";
import { Button } from "../../../src/design/Button";
import { tokens } from "../../../src/design/tokens";
import { t } from "../../../src/i18n";
import { track } from "../../../src/analytics";
import { canDetect, detect } from "../../../src/warnings/detect";
import { deleteWarningPhoto, takeWarningPhoto, warningPhotoUri } from "../../../src/warnings/photos";
import { needsTodo, severityFor, sortByUrgency, symbolDef, type Answers, type Severity } from "../../../src/warnings";
import { recordWarning } from "../../../src/db/warnings";
import { ResultCard, type Crop } from "../../../src/warnings/ResultCard";
import { SymbolGrid } from "../../../src/warnings/SymbolArt";
import { warningPickHref } from "../../../src/routes";

type Item = { key: string; symbol: string; answers: Answers; todo: boolean; remind: boolean; crop?: Crop };
type Phase = "capture" | "reading" | "result" | "unsure";

const RANK: Record<Severity, number> = { stop: 0, soon: 1, info: 2 };

function newItem(symbol: string, crop?: Crop): Item {
  const severity = severityFor(symbol, {});
  // pre-ticked, with reminders on, for anything that needs a mechanic
  return { key: `${symbol}-${Math.random().toString(36).slice(2, 7)}`, symbol, answers: {}, todo: needsTodo(symbol, severity), remind: true, crop };
}

/**
 * The warning-light reader: photograph the dashboard (or pick a photo, or pick the symbol from a list), see each
 * lit symbol named with how soon to see a mechanic, answer the one question a photo can't settle, and add the
 * ones that need a mechanic to the car's To-do. Nothing found → "Didn't recognise that one" and the symbol grid,
 * never an empty list.
 */
export default function WarningReader() {
  const router = useRouter();
  const { id, symbol } = useLocalSearchParams<{ id: string; symbol?: string }>();
  const detector = useMemo(() => canDetect(), []);
  const picked = symbol && symbolDef(symbol) ? symbol : undefined;
  const [phase, setPhase] = useState<Phase>(picked ? "result" : "capture");
  const [items, setItems] = useState<Item[]>(() => (picked ? [newItem(picked)] : []));
  const [photo, setPhoto] = useState<string | undefined>();
  const input = useRef<"camera" | "library" | "picker">(picked ? "picker" : "camera");
  // The scan's photo, until an item saved on Done takes it. Leaving without saving deletes it: a full-quality
  // dashboard photo per scan would otherwise pile up in the documents directory (and the iCloud backup).
  const unsaved = useRef<string | undefined>(undefined);
  useEffect(() => () => {
    if (unsaved.current) deleteWarningPhoto(unsaved.current);
  }, []);

  const severityOf = (it: Item) => severityFor(it.symbol, it.answers);
  const update = (key: string, patch: Partial<Item>) => setItems((list) => list.map((i) => (i.key === key ? { ...i, ...patch } : i)));

  async function scan(source: "camera" | "library") {
    if (!id) return;
    input.current = source;
    const name = await takeWarningPhoto(source).catch(() => null);
    // cancelled or permission refused: stay here, the other ways in still work
    if (!name) return;
    track("warning_scan_started", { source: "vehicle", input: source });
    unsaved.current = name;
    setPhoto(name);
    setPhase("reading");
    const started = Date.now();
    const uri = warningPhotoUri(name);
    const res = await detect(uri).catch(() => ({ status: "unavailable" as const }));
    if (res.status === "found") {
      // one card per symbol: the most confident box
      const best = new Map<string, (typeof res.detections)[number]>();
      for (const d of res.detections) if ((best.get(d.symbol)?.score ?? -1) < d.score) best.set(d.symbol, d);
      const found = [...best.values()].map((d) => newItem(d.symbol, { uri, box: d.box, width: res.width, height: res.height }));
      const sorted = sortByUrgency(found.map((i) => ({ ...i, severity: severityFor(i.symbol, {}) })));
      setItems(sorted);
      setPhase("result");
      track("warning_scan_result", {
        count: sorted.length,
        classes: sorted.map((i) => i.symbol).join(","),
        max_severity: sorted[0].severity,
        ms: Date.now() - started,
        fell_back: false,
      });
    } else {
      setItems([]);
      setPhase("unsure");
      track("warning_scan_result", { count: 0, classes: "", max_severity: "none", ms: Date.now() - started, fell_back: true });
    }
  }

  function addPicked(sym: string) {
    if (items.some((i) => i.symbol === sym)) return setPhase("result");
    setItems((list) => [...list, newItem(sym)].sort((a, b) => RANK[severityOf(a)] - RANK[severityOf(b)]));
    setPhase("result");
  }

  function done() {
    if (!id) return;
    let saved = false;
    for (const it of items) {
      const severity = severityOf(it);
      if (!it.todo || !needsTodo(it.symbol, severity)) continue;
      recordWarning(id, { symbol: it.symbol, severity, flashing: it.answers.flashing, colour: it.answers.colour, photo, remind: it.remind });
      track("warning_added_to_todo", { symbol: it.symbol, severity, remind: it.remind });
      saved = true;
    }
    if (photo && !saved) deleteWarningPhoto(photo);
    unsaved.current = undefined;
    router.back();
  }

  if (phase === "capture") {
    return (
      <Screen title={t("warnings.capture.title")}>
        {detector ? (
          <>
            <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{t("warnings.capture.tip")}</Text>
            <Button label={t("warnings.capture.take")} onPress={() => void scan("camera")} />
            <Button label={t("warnings.capture.choose")} variant="secondary" onPress={() => void scan("library")} />
          </>
        ) : null}
        <Button
          label={t("warnings.capture.pick")}
          variant={detector ? "secondary" : "primary"}
          onPress={() => {
            track("warning_scan_started", { source: "vehicle", input: "picker" });
            if (id) router.replace(warningPickHref(id));
          }}
        />
        {detector ? <Text style={{ ...tokens.text.caption, color: tokens.color.textFaint }}>{t("warnings.capture.private")}</Text> : null}
      </Screen>
    );
  }

  if (phase === "reading") {
    return (
      <Screen>
        <View style={{ alignItems: "center", gap: tokens.space.md, paddingTop: tokens.space.xxl }}>
          <ActivityIndicator />
          <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{t("warnings.capture.reading")}</Text>
        </View>
      </Screen>
    );
  }

  if (phase === "unsure") {
    return (
      <Screen title={t("warnings.result.unsure")}>
        <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{t("warnings.result.unsureBody")}</Text>
        <SymbolGrid onPick={addPicked} />
        <Text style={{ ...tokens.text.caption, color: tokens.color.textFaint }}>{t("warnings.pick.none")}</Text>
      </Screen>
    );
  }

  return (
    <Screen title={t("warnings.result.found", { count: items.length })}>
      {items.map((it) => {
        const severity = severityOf(it);
        return (
          <ResultCard
            key={it.key}
            symbol={it.symbol}
            severity={severity}
            crop={it.crop}
            answers={it.answers}
            onAnswer={(a) => {
              if (a.flashing && a.flashing !== it.answers.flashing) track("warning_flashing_answered", { answer: a.flashing });
              // a newly urgent answer re-ticks the To-do; an answer that makes it info clears it
              update(it.key, { answers: a, todo: needsTodo(it.symbol, severityFor(it.symbol, a)) });
            }}
            addToTodo={it.todo}
            remind={it.remind}
            onToggleTodo={() => update(it.key, { todo: !it.todo })}
            onToggleRemind={(on) => update(it.key, { remind: on })}
            showTodo={needsTodo(it.symbol, severity)}
          />
        );
      })}
      <Button label={t("warnings.result.done")} onPress={done} />
      <Button label={t("warnings.capture.pick")} variant="secondary" onPress={() => setPhase("unsure")} />
    </Screen>
  );
}
