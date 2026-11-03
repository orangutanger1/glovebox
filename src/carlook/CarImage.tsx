import { useEffect, useState } from "react";
import { Image, StyleSheet, View, type ViewStyle } from "react-native";
import { carLayers, localLayers, type LayerUris } from "./files";
import type { CarPicture } from "./match";

/**
 * The owner's car, drawn in their paint: three stacked images, as
 * design-source/classic-plus/v2/real/carlayers.py composites them —
 * base (glass, tyres, trim, shadow), the paint (white shading layer tinted),
 * then the clear-coat highlight in white. Draws nothing until the layers are
 * on the phone, so a slow or failed download leaves no broken frame.
 */
export function CarImage({ picture, hex, style }: { picture: CarPicture; hex: string; style?: ViewStyle }) {
  const [uris, setUris] = useState<LayerUris | null>(() => localLayers(picture.id));
  useEffect(() => {
    let live = true;
    setUris(localLayers(picture.id));
    carLayers(picture.id).then((u) => live && setUris(u));
    return () => {
      live = false;
    };
  }, [picture.id]);

  return (
    <View style={[{ width: "100%", aspectRatio: picture.aspect }, style]} accessibilityIgnoresInvertColors>
      {uris && (
        <>
          <Image source={{ uri: uris.base }} style={StyleSheet.absoluteFill} resizeMode="contain" />
          <Image source={{ uri: uris.shade }} style={StyleSheet.absoluteFill} resizeMode="contain" tintColor={hex} />
          <Image source={{ uri: uris.gloss }} style={StyleSheet.absoluteFill} resizeMode="contain" />
        </>
      )}
    </View>
  );
}
