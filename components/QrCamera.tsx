import React from "react";
import { CameraView, useCameraPermissions } from "expo-camera";

export { useCameraPermissions };

/** Live camera that reads QR codes. The browser version is QrCamera.web.tsx. */
export function QrCamera({ onScan }: { onScan?: (data: string) => void }) {
  return (
    <CameraView
      style={{ flex: 1 }}
      facing="back"
      barcodeScannerSettings={{ barcodeTypes: ["qr"] }}
      onBarcodeScanned={onScan ? ({ data }) => onScan(data) : undefined}
    />
  );
}
