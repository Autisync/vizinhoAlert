import React from "react";

/** Only the iPhone's browser needs this; see InstallGate.web.tsx. */
export function InstallGate({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
