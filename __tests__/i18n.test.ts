jest.mock("@react-native-async-storage/async-storage", () =>
  require("@react-native-async-storage/async-storage/jest/async-storage-mock")
);
jest.mock("expo-localization", () => ({ getLocales: () => [{ languageCode: "pt" }] }));

import { getLocale, setLocale, t } from "@/lib/i18n";
import { formatCountdown } from "@/lib/format";

describe("i18n", () => {
  it("follows the phone language by default", () => {
    expect(getLocale()).toBe("pt");
    expect(t("alert.towing_risk")).toBe("Risco de reboque");
  });

  it("switches language and fills placeholders", async () => {
    await setLocale("en");
    expect(t("home.sentTo", { name: "Blue Clio" })).toBe("To Blue Clio");
    expect(t("settings.version", { v: "1.2.0" })).toBe("Version 1.2.0");
    await setLocale(null);
    expect(getLocale()).toBe("pt");
  });

  it("formats in the current language", () => {
    const inTwoDays = new Date(Date.now() + 2.5 * 86400000).toISOString();
    expect(formatCountdown(inTwoDays)).toBe("faltam 2 d");
  });
});
