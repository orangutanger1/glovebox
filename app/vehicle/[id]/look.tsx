import { useEffect, useMemo, useState } from "react";
import { Pressable, Text, View } from "react-native";
import { Stack, useLocalSearchParams, useRouter } from "expo-router";
import { Screen } from "../../../src/design/Screen";
import { tokens } from "../../../src/design/tokens";
import { getVehicle } from "../../../src/db/vehicles";
import { t } from "../../../src/i18n";
import { CarImage } from "../../../src/carlook/CarImage";
import { BODY_SWATCHES } from "../../../src/carlook/BODY_SWATCHES";
import { CAR_PICTURES } from "../../../src/carlook/flag";
import { paintFor, saveLook, savedLook, type SavedLook } from "../../../src/carlook/look";
import { carPicture } from "../../../src/carlook/match";

/**
 * Picking the paint for a car's picture (Classic+). A model we drew offers the
 * colours it was sold in, by their factory names; a body-type picture offers a
 * short list of common colours. The choice saves on tap — there is nothing
 * else on the screen to confirm. Unreachable while the flag is off.
 */
export default function CarLookScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const vehicle = useMemo(() => getVehicle(id), [id]);
  const picture = useMemo(() => (CAR_PICTURES && vehicle ? carPicture(vehicle) : null), [vehicle]);
  const [look, setLook] = useState<SavedLook | null>(() => (picture ? paintFor(picture, savedLook(id)) : null));

  useEffect(() => {
    if (!picture && router.canGoBack()) router.back();
  }, [picture, router]);
  if (!picture || !look) return null;
  const options: [string, string][] =
    picture.kind === "model" ? picture.paints : BODY_SWATCHES.map((hex) => ["", hex]);
  const pick = (paint: string, hex: string) => {
    const next = { paint, hex };
    saveLook(id, next);
    setLook(next);
  };

  return (
    <Screen>
      <Stack.Screen options={{ title: t("vehicle.look.title") }} />
      <CarImage picture={picture} hex={look.hex} style={{ marginVertical: tokens.space.lg }} />
      <Text style={{ ...tokens.text.caption, color: tokens.color.textFaint, marginBottom: tokens.space.md }}>
        {picture.kind === "model" ? t("vehicle.look.factory") : t("vehicle.look.bodyHint")}
      </Text>
      <View style={picture.kind === "model" ? { gap: tokens.space.xs } : { flexDirection: "row", flexWrap: "wrap", gap: tokens.space.sm }}>
        {options.map(([paint, hex], i) => {
          const on = look.hex === hex && look.paint === paint;
          return (
            <Pressable
              key={`${paint}${hex}`}
              onPress={() => pick(paint, hex)}
              accessibilityRole="radio"
              accessibilityState={{ selected: on }}
              accessibilityLabel={paint || t("vehicle.look.swatch", { index: i + 1, total: options.length })}
              style={{
                flexDirection: "row",
                alignItems: "center",
                gap: tokens.space.md,
                paddingVertical: tokens.space.sm,
                paddingHorizontal: tokens.space.md,
                borderRadius: tokens.radius.md,
                backgroundColor: on ? tokens.color.surface : "transparent",
              }}
            >
              <View
                style={{
                  width: 28,
                  height: 28,
                  borderRadius: 14,
                  backgroundColor: hex,
                  borderWidth: 1,
                  borderColor: "rgba(0,0,0,0.12)",
                }}
              />
              {paint ? <Text style={{ ...tokens.text.body, color: tokens.color.text, flex: 1 }}>{paint}</Text> : null}
            </Pressable>
          );
        })}
      </View>
    </Screen>
  );
}
