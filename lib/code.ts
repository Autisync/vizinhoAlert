/** Recovery codes look like ABCD-2345-WXYZ (see generate_recovery_code on the API). */
const CODE_LENGTH = 12;

/** Group what the owner types into XXXX-XXXX-XXXX. */
export function formatRecoveryCode(input: string): string {
  const raw = input.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, CODE_LENGTH);
  return raw.match(/.{1,4}/g)?.join("-") ?? "";
}

export function isCompleteRecoveryCode(input: string): boolean {
  return formatRecoveryCode(input).replace(/-/g, "").length === CODE_LENGTH;
}
