import { expect, test } from "@playwright/test";

test("public homepage renders in English and Nepali and protects doctor route", async ({
  page,
}) => {
  await page.goto("/en");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByRole("link", { name: /Patient Login/i })).toBeVisible();

  await page.getByRole("link", { name: "नेपाली" }).click();
  await expect(page).toHaveURL(/\/ne$/);
  await expect(page.getByRole("link", { name: /बिरामी लगइन/i })).toBeVisible();

  // Fail-closed route guard redirects unauthenticated doctor route access
  await page.goto("/en/doctor/dashboard");
  await expect(page).toHaveURL(/doctor-login/);
});
