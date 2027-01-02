import React from "react";
import { View } from "react-native";
import Svg, { Circle, Path } from "react-native-svg";

import type { Locale } from "@/lib/i18n";

/** Portugal or United Kingdom, drawn because Windows shows no flag emoji. Same as backend/app/web/flags.py. */
export function Flag({ locale, width = 24 }: { locale: Locale; width?: number }) {
  return (
    <View style={{ borderRadius: 4, overflow: "hidden", width, height: (width * 2) / 3 }}>
      <Svg width={width} height={(width * 2) / 3} viewBox="0 0 24 16">
        {locale === "pt" ? (
          <>
            <Path fill="#d52b1e" d="M0 0h24v16H0z" />
            <Path fill="#046a38" d="M0 0h9.6v16H0z" />
            <Circle cx={9.6} cy={8} r={3.5} fill="#ffe900" />
            <Path fill="#d52b1e" d="M7.6 5.8h4v2.7a2 2 0 0 1-4 0z" />
            <Path fill="#fff" d="M8.4 6.6h2.4v1.9a1.2 1.2 0 0 1-2.4 0z" />
            <Circle cx={9.6} cy={8} r={0.7} fill="#003399" />
          </>
        ) : (
          <>
            <Path fill="#012169" d="M0 0h24v16H0z" />
            <Path stroke="#fff" strokeWidth={3.2} d="M0 0l24 16M24 0L0 16" />
            <Path stroke="#c8102e" strokeWidth={1.3} d="M0 0l24 16M24 0L0 16" />
            <Path stroke="#fff" strokeWidth={5.3} d="M12 0v16M0 8h24" />
            <Path stroke="#c8102e" strokeWidth={3.2} d="M12 0v16M0 8h24" />
          </>
        )}
      </Svg>
    </View>
  );
}
