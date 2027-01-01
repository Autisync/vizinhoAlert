import { formatCode, isCompleteCode } from "@/lib/code";

describe("recovery codes", () => {
  it("groups typed or pasted codes", () => {
    expect(formatCode("abcd2")).toBe("ABCD-2");
    expect(formatCode(" abcd 2345-wxyz ")).toBe("ABCD-2345-WXYZ");
    expect(formatCode("")).toBe("");
  });

  it("knows when a code is complete", () => {
    expect(isCompleteCode("ABCD-2345-WXY")).toBe(false);
    expect(isCompleteCode("abcd2345wxyz")).toBe(true);
  });
});
