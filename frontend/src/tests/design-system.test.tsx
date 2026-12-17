import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { AuthLoginCard } from "@/components/auth/AuthLoginCard";

describe("Vinay Design System & Form Validation", () => {
  it("renders accessible button with minimum 44px touch target class", () => {
    render(<Button>Book Visit</Button>);
    const btn = screen.getByRole("button", { name: "Book Visit" });
    expect(btn.className).toContain("min-h-[44px]");
  });

  it("renders alert with status role", () => {
    render(
      <Alert variant="warning" title="Emergency Notice">
        Not an emergency service
      </Alert>
    );
    expect(screen.getByRole("status")).toHaveTextContent("Emergency Notice");
  });

  it("renders native patient authentication fields", () => {
    render(
      <AuthLoginCard
        mode="patient"
        title="Patient Login"
        subtitle="Sign in with +977"
      />
    );

    expect(screen.getByLabelText("Nepal phone number")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
  });
});
