/** Browser only: whether the web app runs from the home screen, and how to put it there. */
type InstallPrompt = Event & { prompt: () => Promise<void> };

const inBrowser = typeof window !== "undefined" && typeof navigator !== "undefined";
let prompt: InstallPrompt | null = null;
const listeners = new Set<() => void>();

if (inBrowser && typeof window.addEventListener === "function") {
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    prompt = event as InstallPrompt;
    listeners.forEach((l) => l());
  });
  window.addEventListener("appinstalled", () => {
    prompt = null;
    listeners.forEach((l) => l());
  });
}

/** iPads say they are Macs, but Macs have no touch screen. */
export const isAppleMobile = (): boolean =>
  /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);

export const isInstalled = (): boolean =>
  matchMedia("(display-mode: standalone)").matches || (navigator as { standalone?: boolean }).standalone === true;

export const canInstall = (): boolean => prompt !== null;

export function subscribeInstall(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export async function install(): Promise<void> {
  const event = prompt;
  prompt = null; // a prompt can only be used once
  listeners.forEach((l) => l());
  await event?.prompt();
}
