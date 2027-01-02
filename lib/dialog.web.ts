/** React Native's Alert does nothing in a browser, so DialogHost.web.tsx draws it. */
import type { AlertButton } from "react-native";

export type DialogButton = AlertButton;
export type Dialog = { title: string; body?: string; buttons: DialogButton[] };

let queue: Dialog[] = [];
const listeners = new Set<() => void>();
const changed = () => listeners.forEach((l) => l());

export function showDialog(title: string, body?: string, buttons: DialogButton[] = [{ text: "OK" }]): void {
  queue = [...queue, { title, body, buttons }];
  changed();
}

export const currentDialog = (): Dialog | null => queue[0] ?? null;

export function closeDialog(): void {
  queue = queue.slice(1);
  changed();
}

export function subscribeDialogs(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
