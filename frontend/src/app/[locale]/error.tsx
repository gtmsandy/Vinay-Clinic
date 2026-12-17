"use client";

import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";

export default function LocaleError({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="mx-auto max-w-xl space-y-4 p-6">
      <Alert variant="danger" title="Something went wrong">
        <p>We could not load this page safely. Please try again.</p>
      </Alert>
      <Button onClick={reset}>Retry</Button>
    </div>
  );
}
