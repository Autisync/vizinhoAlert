/** Activation, recovery and share codes look like ABCD-2345-WXYZ (see generate_code on the API). */
const CODE_LENGTH = 12;

/** Group what someone types into XXXX-XXXX-XXXX. */
export function formatCode(input: string): string {
  const raw = input.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, CODE_LENGTH);
  return raw.match(/.{1,4}/g)?.join("-") ?? "";
}

export function isCompleteCode(input: string): boolean {
  return formatCode(input).replace(/-/g, "").length === CODE_LENGTH;
}

/** The large code printed on stickers, typed when the QR can't be scanned. */
export const SHORT_CODE_LENGTH = 6;

export function normalizeCode(input: string): string {
  return input.toUpperCase().replace(/[^A-Z0-9]/g, "");
}

/** No country rules: a plate only has to match what its owner typed. Same limits as the API. */
export function isPlausiblePlate(input: string): boolean {
  const length = normalizeCode(input).length;
  return length >= 4 && length <= 11;
}
