import { formatRecoveryCode, isCompleteRecoveryCode } from "@/lib/recoveryCode";

describe("recovery codes", () => {
  it("groups typed or pasted codes", () => {
    expect(formatRecoveryCode("abcd2")).toBe("ABCD-2");
    expect(formatRecoveryCode(" abcd 2345-wxyz ")).toBe("ABCD-2345-WXYZ");
    expect(formatRecoveryCode("")).toBe("");
  });

  it("knows when a code is complete", () => {
    expect(isCompleteRecoveryCode("ABCD-2345-WXY")).toBe(false);
    expect(isCompleteRecoveryCode("abcd2345wxyz")).toBe(true);
  });
});
