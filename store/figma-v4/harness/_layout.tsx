import React from "react";
import { Pressable, Text, View } from "react-native";
import { StatusBar } from "expo-status-bar";
import { useFonts } from "expo-font";
import { FONT_ASSETS, markFontsLoaded } from "../src/design/type";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { Stack, useRouter } from "expo-router";
import { tokens } from "../src/design/tokens";
import { t } from "../src/i18n";
import { harnessBoot } from "../shims/seed";

// Screenshot harness root: seeds demo data for the language and arm in the URL, then
// renders the app's own stack and header chrome (copied from the real _layout).
const boot = harnessBoot();

export default function RootLayout() {
  const [fontsLoaded] = useFonts(FONT_ASSETS);
  if (fontsLoaded) markFontsLoaded();
  if (!fontsLoaded) return null;
  return <Chrome localeEpoch={0} fatal={null} holding={false} redesign={boot.redesign} />;
}

/**
 * The stack and its header chrome.
 *
 * `localeEpoch` is passed down because it is the tree's key; the router is
 * re-read rather than threaded, since `useRouter` is a hook and this is a
 * component.
 *
 * `fatal` is drawn over the stack rather than in place of it. See the note in
 * `RootLayout` for why nothing may take the navigator's place.
 */
function Chrome({
  localeEpoch,
  fatal,
  holding,
  redesign,
}: {
  localeEpoch: number;
  fatal: string | null;
  holding: boolean;
  /** Passed so that the arm being written at boot re-renders the header. */
  redesign: boolean;
}) {
  const router = useRouter();

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      {/* Arm A of `app_design` is a light page: dark status-bar text. */}
      <StatusBar style={redesign ? "dark" : "light"} />
      <Stack
        key={localeEpoch}
        screenOptions={({ route }) => ({
          headerTitleAlign: "center",
          headerLeft: route.name === "index" ? undefined : () => <GlassBack />,
          headerStyle: { backgroundColor: tokens.color.housing },
          headerTintColor: tokens.color.text,
          headerTitleStyle: { ...tokens.text.body, fontWeight: "600", color: tokens.color.text },
          headerShadowVisible: false,
          contentStyle: { backgroundColor: tokens.color.housing },
          // A chevron with no label. The default label is the previous route's
          // title, which is how the back button came to read "index".
          headerBackButtonDisplayMode: "minimal",
        })}
      >
        {/* Screens built on <Screen> already print their own title in the body,
            so the header title is blanked rather than repeating it two lines
            up. Every screen still gets a `title` for the accessibility label —
            without one the route pattern shows through, which is where
            "vehicle/[id]" was coming from. */}
        <Stack.Screen
          name="index"
          options={{
            title: t("layout.garage"),
            headerTitle: "",
            headerRight: () => (
              <Glass><Text style={{ fontSize: 20, color: tokens.color.text }}>⚙︎</Text></Glass>
            ),
          }}
        />
        {/* The onboarding group owns its whole screen. Without this entry the
            root stack gave it a default header: the route name "onboarding"
            printed across the top, and a back chevron beside it that popped the
            entire group and dropped the user into the garage mid-setup —
            "finished" as far as the app was concerned, with a half-filled car
            already written. Onboarding now exits only through its last step. */}
        <Stack.Screen
          name="onboarding"
          options={{ headerShown: false, gestureEnabled: false }}
        />
        {/* Both are arrived at by replacing whatever was on screen, so there
            is nothing behind them to swipe back to and no header worth
            hanging a chevron in. They print their own titles, or in the case
            of `trial` nothing at all — it is a native paywall on a blank
            housing, not a page. */}
        <Stack.Screen name="winback" options={{ headerShown: false }} />
        {/* Every feature gate awaits this route through `openPaywall`; a full
            screen modal reads as the sheet it replaced, without the header
            or swipe-back a normal push would add. */}
        <Stack.Screen
          name="paywall"
          options={{ headerShown: false, presentation: "fullScreenModal" }}
        />
        {/* No header, no back and no swipe. Being unable to leave without
            subscribing or restoring is what this screen is; a gesture out of
            it would drop the user into the garage it exists to close. */}
        <Stack.Screen name="trial" options={{ headerShown: false }} />
        {/* No header and no back: onboarding has already been completed by the
            time this mounts, so there is nothing behind it to return to. */}
        <Stack.Screen name="subscribed" options={{ headerShown: false, gestureEnabled: false }} />
        <Stack.Screen name="catchup" options={{ headerShown: false, gestureEnabled: false }} />
        <Stack.Screen name="settings" options={{ title: t("layout.settings"), headerTitle: "" }} />
        <Stack.Screen name="intervals" options={{ title: t("layout.intervals"), headerTitle: "" }} />
        {/* Titled from the screen's own fragment rather than a `layout.*` key:
            the header and the h1 are the same word, and a second key for it is
            a second thing to translate and to let drift. */}
        <Stack.Screen name="insights" options={{ title: t("insights.title"), headerTitle: "" }} />
        <Stack.Screen name="language" options={{ title: t("language.title"), headerTitle: "" }} />
        <Stack.Screen name="vehicle/new" options={{ title: t("layout.addVehicle"), headerTitle: "" }} />
        {/* The one screen with no body title: it names the vehicle in the
            header instead, set from the row in the screen itself. */}
        <Stack.Screen name="vehicle/[id]" options={{ title: t("layout.vehicle") }} />
        <Stack.Screen
          name="vehicle/[id]/log"
          options={{ title: t("layout.logService"), headerTitle: "" }}
        />
        {/* Titled from the vehicle fragment for the same reason the fuel
            routes are: the header and the screen's own h1 say the same three
            words, and a `layout.*` twin of each is a second thing to keep in
            eleven languages. Blank header title because the body prints one. */}
        <Stack.Screen
          name="vehicle/[id]/edit"
          options={{ title: t("vehicle.edit.title"), headerTitle: "" }}
        />
        {/* Both fuel routes were missing from this list, and a route with no
            entry here gets no title at all — so the header printed the route
            pattern instead, which is how "vehicle/[id]/fuel/new" came to be the
            heading over Log fuel. Titled from the fuel fragment rather than new
            `layout.*` keys: the header and the screen's own h1 are the same
            words, and a second key for each is a second thing to translate.

            The form blanks its header title because it prints one in the body;
            the history does not print one, so its header keeps the text. */}
        <Stack.Screen
          name="vehicle/[id]/fuel/index"
          options={{ title: t("fuel.history.title") }}
        />
        <Stack.Screen
          name="vehicle/[id]/fuel/new"
          options={{ title: t("fuel.form.title"), headerTitle: "" }}
        />
        {/* Both print their own title in the body, like the other forms. */}
        <Stack.Screen
          name="vehicle/[id]/document"
          options={{ title: t("documents.form.title"), headerTitle: "" }}
        />
        <Stack.Screen name="checkin" options={{ title: t("checkin.title"), headerTitle: "" }} />
        {/* A service explainer: a sheet over whatever opened it, so closing it
            puts the owner back on the row they tapped. */}
        <Stack.Screen
          name="explain"
          options={{
            title: t("explain.what"),
            headerShown: false,
            presentation: "formSheet",
            sheetAllowedDetents: [0.7, 1],
            sheetGrabberVisible: true,
            sheetCornerRadius: tokens.radius.xl,
          }}
        />
      </Stack>
      {/* Opaque and empty, over a mounted stack (see the note in RootLayout
          on why nothing may replace the navigator). */}
      {holding && fatal === null && (
        <View
          testID="launch-cover"
          pointerEvents="auto"
          style={{ position: "absolute", top: 0, right: 0, bottom: 0, left: 0, backgroundColor: tokens.color.housing }}
        />
      )}
      {/* Arm A only: opens the dark native splash onto the light page. */}
      
      
    </GestureHandlerRootView>
  );
}

// iOS 26 bar buttons sit in a round glass bubble; the web header has none, so the
// harness draws one (screenshot fidelity only).
function Glass({ children }: { children: React.ReactNode }) {
  const light = boot.redesign;
  return (
    <View style={{ width: 44, height: 44, borderRadius: 22, alignItems: "center", justifyContent: "center",
      marginHorizontal: 16,
      backgroundColor: light ? "rgba(255,255,255,0.92)" : "rgba(255,255,255,0.08)",
      borderWidth: 1, borderColor: light ? "rgba(0,0,0,0.04)" : "rgba(255,255,255,0.10)",
      shadowColor: "#000", shadowOpacity: light ? 0.08 : 0, shadowRadius: 10, shadowOffset: { width: 0, height: 3 } }}>
      {children}
    </View>
  );
}
function GlassBack() {
  return (
    <Glass>
      <View style={{ width: 13, height: 13, marginLeft: 5, borderLeftWidth: 2.6, borderBottomWidth: 2.6,
        borderColor: tokens.color.text, transform: [{ rotate: "45deg" }], borderRadius: 1.5 }} />
    </Glass>
  );
}
