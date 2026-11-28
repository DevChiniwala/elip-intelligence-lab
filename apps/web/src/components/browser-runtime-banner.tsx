"use client";
import { useSyncExternalStore } from "react";
import { Database } from "lucide-react";
import { runtimeStatus, subscribeRuntime } from "@/lib/browser-api";

export function BrowserRuntimeBanner() {
  const status = useSyncExternalStore(
    subscribeRuntime,
    runtimeStatus,
    () => "Preparing the local Python engine…",
  );
  return (
    <div className="browser-runtime-banner" role="status">
      <Database size={15} />
      <div>
        <strong>Private browser demo</strong>
        <span>{status}</span>
      </div>
      <small>Real Python logic · data stays on this device</small>
    </div>
  );
}
