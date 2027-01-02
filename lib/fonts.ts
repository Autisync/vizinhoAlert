import { useFonts } from "expo-font";
import { IBMPlexMono_400Regular } from "@expo-google-fonts/ibm-plex-mono/400Regular";
import { SpaceGrotesk_700Bold } from "@expo-google-fonts/space-grotesk/700Bold";

/** True once the app's fonts can be used. */
export function useAppFonts(): boolean {
  const [loaded] = useFonts({ SpaceGrotesk_700Bold, IBMPlexMono_400Regular });
  return loaded;
}
