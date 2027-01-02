import type { ViewStyle } from "react-native";

/** Each screen rises gently into place; public/index.html turns this off for people who prefer less motion. */
export const screenEntrance = {
  animationKeyframes: { from: { opacity: 0, transform: [{ translateY: 14 }] }, to: { opacity: 1, transform: [{ translateY: 0 }] } },
  animationDuration: "280ms",
  animationTimingFunction: "cubic-bezier(.2,0,0,1)",
} as unknown as ViewStyle;

/** Whether this person asked their device for less motion. */
export const reducedMotion = (): boolean => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
