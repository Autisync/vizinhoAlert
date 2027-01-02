/**
 * expo-camera loads its QR reader from another company's server in a browser.
 * This reads the codes on the page itself, so nothing leaves the phone.
 */
import React, { useCallback, useEffect, useRef, useState } from "react";

type Permission = { granted: boolean; canAskAgain: boolean };

const openCamera = () =>
  navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: "environment", width: { ideal: 1280 } } });
const stop = (stream: MediaStream | null) => stream?.getTracks().forEach((track) => track.stop());

// Opened by the permission request and handed to the view, so the browser asks only once.
let opened: MediaStream | null = null;

export function useCameraPermissions(): [Permission | null, () => Promise<void>] {
  const [permission, setPermission] = useState<Permission | null>({ granted: false, canAskAgain: true });
  const asking = useRef(false);
  const mounted = useRef(true);

  const request = useCallback(async () => {
    if (asking.current) return;
    asking.current = true;
    try {
      const stream = await openCamera();
      if (!mounted.current) return stop(stream);
      stop(opened);
      opened = stream;
      setPermission({ granted: true, canAskAgain: true });
    } catch {
      // Refused, no camera, or a browser without one: typing the code still works.
      if (mounted.current) setPermission({ granted: false, canAskAgain: false });
    } finally {
      asking.current = false;
    }
  }, []);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      stop(opened);
      opened = null;
    };
  }, []);

  return [permission, request];
}

const SCAN_EVERY_MS = 200;
const MAX_SIDE = 800;

export function QrCamera({ onScan }: { onScan?: (data: string) => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const handler = useRef(onScan);
  handler.current = onScan;

  useEffect(() => {
    let live = true;
    let timer: ReturnType<typeof setTimeout>;
    let own: MediaStream | null = null;
    const canvas = document.createElement("canvas");
    const context = canvas.getContext("2d", { willReadFrequently: true });

    (async () => {
      const { default: jsQR } = await import("jsqr");
      const active = opened?.getTracks().some((track) => track.readyState === "live");
      const stream = active ? opened! : (own = await openCamera());
      const view = video.current;
      if (!live || !view || !context) return stop(own);
      view.srcObject = stream;
      await view.play().catch(() => {});

      const look = () => {
        if (!live) return;
        if (handler.current && view.videoWidth) {
          const scale = Math.min(1, MAX_SIDE / Math.max(view.videoWidth, view.videoHeight));
          canvas.width = Math.round(view.videoWidth * scale);
          canvas.height = Math.round(view.videoHeight * scale);
          context.drawImage(view, 0, 0, canvas.width, canvas.height);
          const image = context.getImageData(0, 0, canvas.width, canvas.height);
          const found = jsQR(image.data, image.width, image.height, { inversionAttempts: "dontInvert" });
          if (found?.data) handler.current(found.data);
        }
        timer = setTimeout(look, SCAN_EVERY_MS);
      };
      look();
    })().catch((error) => console.warn("[VizinhoAlert] Camera failed:", error));

    return () => {
      live = false;
      clearTimeout(timer);
      stop(own);
    };
  }, []);

  return <video ref={video} muted playsInline style={{ width: "100%", height: "100%", objectFit: "cover" }} />;
}
