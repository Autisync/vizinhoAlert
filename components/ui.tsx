/**
 * Small shared building blocks so every screen looks and behaves the same.
 */
import React, { useEffect, useRef, useState } from "react";
import { ActivityIndicator, Animated, Easing, Platform, Pressable, Text, View, TextInput } from "react-native";
import type { LucideIcon } from "@/components/icons";
import { reducedMotion } from "@/lib/motion";

export const COLORS = {
  background: "#1a1d23",
  card: "#22262e",
  border: "#2d3139",
  foreground: "#f4f1ea",
  muted: "#9aa0ab",
  info: "#00d4ff",
  warning: "#ff9500",
  urgent: "#ff3b30",
  ok: "#34c759",
} as const;

export const FONT = {
  bold: { fontFamily: "SpaceGrotesk_700Bold" },
  mono: { fontFamily: "IBMPlexMono_400Regular" },
} as const;

type Variant = "primary" | "secondary" | "danger";

const VARIANT: Record<Variant, { box: string; text: string; spinner: string }> = {
  primary: { box: "bg-info", text: "text-background", spinner: COLORS.background },
  secondary: { box: "bg-border", text: "text-foreground", spinner: COLORS.foreground },
  danger: { box: "bg-urgent/15 border border-urgent/40", text: "text-urgent", spinner: COLORS.urgent },
};

export function Button({
  label,
  onPress,
  variant = "primary",
  busy = false,
  disabled = false,
  icon: Icon,
  compact = false,
}: {
  label: string;
  onPress: () => void;
  variant?: Variant;
  busy?: boolean;
  disabled?: boolean;
  icon?: LucideIcon;
  compact?: boolean;
}) {
  const v = VARIANT[variant];
  const off = disabled || busy;
  return (
    <Pressable
      onPress={onPress}
      disabled={off}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: off, busy }}
      className={`${v.box} ${compact ? "py-2 px-3" : "py-4 px-4"} rounded-xl flex-row items-center justify-center`}
      style={{ opacity: off ? 0.5 : 1 }}
    >
      {busy ? (
        <ActivityIndicator size="small" color={v.spinner} />
      ) : (
        <>
          {Icon ? <Icon size={compact ? 16 : 20} color={v.spinner} /> : null}
          <Text
            className={`${v.text} font-bold ${compact ? "text-sm" : "text-base"} ${Icon ? "ml-2" : ""}`}
            style={FONT.bold}
          >
            {label}
          </Text>
        </>
      )}
    </Pressable>
  );
}

export function EmptyState({
  icon: Icon,
  title,
  body,
  action,
}: {
  icon: LucideIcon;
  title: string;
  body: string;
  action?: { label: string; onPress: () => void };
}) {
  return (
    <View className="items-center justify-center px-6 py-16">
      <View className="w-20 h-20 rounded-full bg-card items-center justify-center mb-6">
        <Icon size={36} color={COLORS.muted} strokeWidth={1.5} />
      </View>
      <Text className="text-foreground text-xl font-bold mb-3 text-center" style={FONT.bold}>
        {title}
      </Text>
      <Text className="text-muted text-center text-base mb-6">{body}</Text>
      {action ? <Button label={action.label} onPress={action.onPress} /> : null}
    </View>
  );
}

export function Banner({
  tone,
  title,
  body,
  onPress,
}: {
  tone: "error" | "warning";
  title: string;
  body?: string;
  onPress?: () => void;
}) {
  const box = tone === "error" ? "bg-urgent/15 border-urgent/40" : "bg-warning/15 border-warning/40";
  return (
    <Pressable
      onPress={onPress}
      disabled={!onPress}
      accessibilityRole={onPress ? "button" : undefined}
      className={`${box} border rounded-xl p-4 mb-4`}
    >
      <Text className="text-foreground text-sm font-medium">{title}</Text>
      {body ? <Text className="text-muted text-xs mt-1">{body}</Text> : null}
    </Pressable>
  );
}

/** Grey placeholder blocks shown while a list loads (no layout jump when data arrives). */
export function SkeletonList({ rows = 3, height = 92 }: { rows?: number; height?: number }) {
  return (
    <View>
      {Array.from({ length: rows }).map((_, i) => (
        <View key={i} className="bg-card rounded-xl mb-4" style={{ height, opacity: 1 - i * 0.2 }} />
      ))}
    </View>
  );
}

export function SegmentedControl<T extends string>({
  options,
  value,
  onChange,
}: {
  options: { value: T; label: string; icon?: React.ReactNode }[];
  value: T;
  onChange: (v: T) => void;
}) {
  const [width, setWidth] = useState(0);
  const index = Math.max(0, options.findIndex((o) => o.value === value));
  const step = Math.max(0, width - 8) / options.length;
  const slide = useRef(new Animated.Value(index)).current;

  // The highlight slides to the chosen option.
  useEffect(() => {
    Animated.timing(slide, {
      toValue: index,
      duration: reducedMotion() ? 0 : 240,
      easing: Easing.bezier(0.2, 0, 0, 1),
      useNativeDriver: Platform.OS !== "web",
    }).start();
  }, [index, slide]);

  return (
    <View
      className="flex-row bg-card rounded-xl p-1"
      accessibilityRole="tablist"
      onLayout={(e) => setWidth(e.nativeEvent.layout.width)}
    >
      {width ? (
        <Animated.View
          style={{
            position: "absolute",
            top: 4,
            bottom: 4,
            left: 4,
            width: step,
            borderRadius: 8,
            backgroundColor: COLORS.border,
            transform: [{ translateX: Animated.multiply(slide, step) }],
          }}
        />
      ) : null}
      {options.map((o) => {
        const on = o.value === value;
        return (
          <Pressable
            key={o.value}
            onPress={() => onChange(o.value)}
            accessibilityRole="tab"
            accessibilityLabel={o.label}
            accessibilityState={{ selected: on }}
            className="flex-1 py-2 rounded-lg flex-row items-center justify-center gap-2"
          >
            {o.icon}
            <Text className={`text-sm font-bold text-center ${on ? "text-foreground" : "text-muted"}`} style={FONT.bold} numberOfLines={1}>
              {o.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

export function Field({
  label,
  help,
  error,
  ...input
}: React.ComponentProps<typeof TextInput> & { label: string; help?: string; error?: string | null }) {
  return (
    <View className="mb-4">
      <Text className="text-foreground text-sm font-medium mb-2">{label}</Text>
      <TextInput
        placeholderTextColor={COLORS.muted}
        className={`bg-card rounded-lg px-4 py-3 text-foreground text-base ${error ? "border border-urgent" : ""}`}
        accessibilityLabel={label}
        {...input}
      />
      {error ? (
        <Text className="text-urgent text-xs mt-2">{error}</Text>
      ) : help ? (
        <Text className="text-muted text-xs mt-2">{help}</Text>
      ) : null}
    </View>
  );
}

export function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <View className="mb-8">
      <Text className="text-foreground text-lg font-semibold mb-4" style={FONT.bold}>
        {title}
      </Text>
      {children}
    </View>
  );
}
