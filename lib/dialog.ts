import { Alert, type AlertButton } from "react-native";

export type DialogButton = AlertButton;

/** A message, or a question with buttons. The browser version is dialog.web.ts. */
export function showDialog(title: string, body?: string, buttons?: DialogButton[]): void {
  Alert.alert(title, body, buttons);
}
