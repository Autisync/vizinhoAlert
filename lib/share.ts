import { Share } from "react-native";
import * as FileSystem from "expo-file-system/legacy";
import * as Sharing from "expo-sharing";

/** "shared", "copied" (browsers with no share sheet) or "unavailable". */
export type ShareResult = "shared" | "copied" | "unavailable";

export async function shareText(message: string): Promise<ShareResult> {
  await Share.share({ message });
  return "shared";
}

/** Open the share sheet with a PNG (print, AirDrop, email, save to Photos/Files). */
export async function sharePng(dataUrl: string, filename: string): Promise<ShareResult> {
  if (!(await Sharing.isAvailableAsync())) return "unavailable";
  const uri = `${FileSystem.cacheDirectory}${filename}`;
  await FileSystem.writeAsStringAsync(uri, dataUrl.replace(/^data:image\/png;base64,/, ""), {
    encoding: FileSystem.EncodingType.Base64,
  });
  await Sharing.shareAsync(uri, { mimeType: "image/png", dialogTitle: "VizinhoAlert", UTI: "public.png" });
  return "shared";
}
