import { AccessibilityInfo, type ViewStyle } from "react-native";

/** Phones slide between screens by themselves. */
export const screenEntrance: ViewStyle = {};

let reduced = false;
AccessibilityInfo.isReduceMotionEnabled().then((on) => (reduced = on)).catch(() => {});
AccessibilityInfo.addEventListener("reduceMotionChanged", (on) => (reduced = on));

/** Whether this person asked their device for less motion. */
export const reducedMotion = (): boolean => reduced;
