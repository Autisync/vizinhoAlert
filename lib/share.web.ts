import type { ShareResult } from "@/lib/share";

const cancelled = (error: unknown) => (error as Error)?.name === "AbortError";
// Computers have a share sheet too, but there people expect a copy or a download.
const onPhone = () => matchMedia("(pointer: coarse)").matches;

export async function shareText(message: string): Promise<ShareResult> {
  if (onPhone() && navigator.share) {
    try {
      await navigator.share({ text: message });
      return "shared";
    } catch (error) {
      if (cancelled(error)) return "shared";
    }
  }
  try {
    await navigator.clipboard.writeText(message);
    return "copied";
  } catch {
    return "unavailable";
  }
}

function toFile(dataUrl: string, filename: string): File {
  const bytes = Uint8Array.from(atob(dataUrl.split(",")[1]), (c) => c.charCodeAt(0));
  return new File([bytes], filename, { type: "image/png" });
}

export async function sharePng(dataUrl: string, filename: string): Promise<ShareResult> {
  const file = toFile(dataUrl, filename);
  if (onPhone() && navigator.canShare?.({ files: [file] })) {
    try {
      await navigator.share({ files: [file] });
      return "shared";
    } catch (error) {
      if (cancelled(error)) return "shared";
    }
  }
  const url = URL.createObjectURL(file);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
  return "shared";
}
