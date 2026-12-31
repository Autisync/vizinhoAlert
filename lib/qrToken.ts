// Hosts our stickers point at (QR_CODE_BASE_URL on the API). Anything else is not ours.
// 46.224.205.82:8000 is the address the first stickers were printed with (http).
const QR_HOSTS = (process.env.EXPO_PUBLIC_QR_HOSTS ?? "vizinhoalert.eu,www.vizinhoalert.eu,api.vizinhoalert.eu,46.224.205.82:8000")
  .split(",")
  .map((h: string) => h.trim().toLowerCase())
  .filter(Boolean);

// The API issues secrets.token_urlsafe(32): 43 URL-safe characters.
const TOKEN_RE = /^[A-Za-z0-9_-]{32,64}$/;

/** The vehicle token from a VizinhoAlert sticker, or null for any other QR code. */
export function extractQrToken(data: string): string | null {
  const text = data.trim();
  if (TOKEN_RE.test(text)) return text;

  const match = text.match(/^https?:\/\/([^/?#]+)\/vehicle\/([^/?#]+)\/?(?:[?#].*)?$/i);
  if (!match) return null;
  const [, host, token] = match;
  if (!QR_HOSTS.includes(host.toLowerCase())) return null;
  // Plain http only for the legacy address; the real domain is always https.
  if (text.toLowerCase().startsWith("http:") && host !== "46.224.205.82:8000") return null;
  return TOKEN_RE.test(token) ? token : null;
}
