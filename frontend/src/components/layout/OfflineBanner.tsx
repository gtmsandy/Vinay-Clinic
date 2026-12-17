"use client";

import * as React from "react";
import { WifiOff } from "lucide-react";

export function OfflineBanner() {
  const offline = !React.useSyncExternalStore(
    (onStoreChange) => {
      window.addEventListener("offline", onStoreChange);
      window.addEventListener("online", onStoreChange);
      return () => {
        window.removeEventListener("offline", onStoreChange);
        window.removeEventListener("online", onStoreChange);
      };
    },
    () => navigator.onLine,
    () => true,
  );

  if (!offline) return null;

  return (
    <div
      role="alert"
      className="flex items-center justify-center gap-2 bg-warning-bg px-4 py-2 text-sm font-medium text-warning"
    >
      <WifiOff className="h-4 w-4 shrink-0" aria-hidden="true" />
      <span>
        You are offline. Live clinic updates, bookings, and private records are unavailable until reconnected.
      </span>
    </div>
  );
}
