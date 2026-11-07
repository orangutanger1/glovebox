import { useState } from "react";
import { Text, View } from "react-native";
import { dateFromParts, noonDaysAgo, partsFromDate } from "../format";
import { t } from "../i18n";
import { Chip } from "./Chip";
import { DateWheel } from "./DateWheel";
import { tokens } from "./tokens";

/** Sentinel rather than a magic number of days, so "custom" can never collide
 *  with a real offset. */
const CUSTOM = "custom";

const QUICK = [
  { suffix: "today", days: 0 },
  { suffix: "yesterday", days: 1 },
] as const;

/** A form's "when": Today and Yesterday cover the common case in one tap;
 *  anything older is dialled in on the wheel. */
export function useWhen() {
  const [daysAgo, setDaysAgo] = useState<number | typeof CUSTOM>(0);
  // Opens on today, so the wheels start somewhere true and the user rolls back
  // from it rather than building a date from nothing.
  const [customDate, setCustomDate] = useState(() => partsFromDate(new Date()));
  return {
    daysAgo,
    setDaysAgo,
    customDate,
    setCustomDate,
    /** The chosen day. No validation branch for a custom date: the wheels
     *  cannot be parked on a date that doesn't exist or hasn't happened. */
    date: (): Date => (daysAgo === CUSTOM ? dateFromParts(customDate) : noonDaysAgo(daysAgo)),
  };
}

/** The chips and wheel for `useWhen`. `copy` is the catalog prefix holding
 *  `when`, `today`, `yesterday` and `otherDate`. */
export function WhenPicker({ when, copy }: { when: ReturnType<typeof useWhen>; copy: string }) {
  const { daysAgo, setDaysAgo, customDate, setCustomDate } = when;
  return (
    <>
      <Text style={{ ...tokens.text.legend, color: tokens.color.textMuted }}>
        {t(`${copy}.when`)}
      </Text>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: tokens.space.sm }}>
        {QUICK.map((w) => (
          <Chip
            key={`${copy}.${w.suffix}`}
            label={t(`${copy}.${w.suffix}`)}
            selected={daysAgo === w.days}
            onPress={() => setDaysAgo(w.days)}
          />
        ))}
        <Chip
          label={t(`${copy}.otherDate`)}
          selected={daysAgo === CUSTOM}
          onPress={() => setDaysAgo(CUSTOM)}
        />
      </View>
      {daysAgo === CUSTOM ? <DateWheel value={customDate} onChange={setCustomDate} /> : null}
    </>
  );
}
