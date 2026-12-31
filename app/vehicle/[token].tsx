import { Redirect, useLocalSearchParams } from "expo-router";

/**
 * A sticker link opened in the app (vizinhoalert://vehicle/<token>, or the web
 * address once app links are set up) goes straight to the alert picker.
 */
export default function VehicleLink() {
  const { token } = useLocalSearchParams<{ token: string }>();
  return <Redirect href={{ pathname: "/scan", params: { token: String(token ?? "") } }} />;
}
