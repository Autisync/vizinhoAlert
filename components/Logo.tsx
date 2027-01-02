import React from "react";
import { View } from "react-native";
import Svg, { Path } from "react-native-svg";

import { COLORS } from "@/components/ui";
import { ALERT, CAR, LAMPS, LOGO_BOX, VIZINHO, WAVE } from "@/components/logoPaths";

/** The official logo for dark backgrounds: the symbol and the name. */
export function Logo({ height = 44 }: { height?: number }) {
  return (
    <View accessible accessibilityRole="header" accessibilityLabel="VizinhoAlert">
      <Svg width={(height * LOGO_BOX[2]) / LOGO_BOX[3]} height={height} viewBox={LOGO_BOX.join(" ")}>
        <Path d={CAR} fill={COLORS.foreground} fillRule="evenodd" />
        <Path d={LAMPS} fill={COLORS.warning} />
        <Path d={WAVE} fill="none" stroke={COLORS.info} strokeWidth={5} strokeLinecap="round" />
        <Path d={VIZINHO} fill={COLORS.foreground} />
        <Path d={ALERT} fill={COLORS.info} />
      </Svg>
    </View>
  );
}
