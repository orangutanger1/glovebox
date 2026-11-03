import { useCallback, useState } from "react";
import { Pressable, Text } from "react-native";
import { useFocusEffect, useRouter } from "expo-router";
import { tokens } from "../design/tokens";
import { t } from "../i18n";
import { CarImage } from "./CarImage";
import { CAR_PICTURES } from "./flag";
import { paintFor, savedLook } from "./look";
import { carPicture, type VehicleForPicture } from "./match";

/**
 * The car picture at the top of a vehicle, in the owner's paint, with the
 * paint's name under it; tapping it opens the paint picker. Renders nothing
 * while the flag is off, or when there is neither a model match nor a body type.
 */
export function CarHero({ vehicleId, vehicle }: { vehicleId: string; vehicle: VehicleForPicture | null }) {
  const router = useRouter();
  const [saved, setSaved] = useState(() => (CAR_PICTURES ? savedLook(vehicleId) : null));
  useFocusEffect(
    useCallback(() => {
      if (CAR_PICTURES) setSaved(savedLook(vehicleId));
    }, [vehicleId]),
  );
  if (!CAR_PICTURES || !vehicle) return null;
  const picture = carPicture(vehicle);
  if (!picture) return null;
  const look = paintFor(picture, saved);
  return (
    <Pressable
      onPress={() => router.push(`/vehicle/${vehicleId}/look` as never)}
      accessibilityRole="button"
      accessibilityLabel={t("vehicle.look.change")}
      style={({ pressed }) => ({ opacity: pressed ? 0.85 : 1, gap: tokens.space.xs, marginBottom: tokens.space.md })}
    >
      <CarImage picture={picture} hex={look.hex} />
      {look.paint ? (
        <Text style={{ ...tokens.text.caption, color: tokens.color.textFaint, textAlign: "center" }}>{look.paint}</Text>
      ) : null}
    </Pressable>
  );
}
