import { expect, test, type Page } from "@playwright/test";

async function registerAndLogin(page: Page) {
  const email = `phase29-${Date.now()}@example.com`;
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Phase 29 Browser Test");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("phase29-test-password");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("phase29-test-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/$/);
}

test("cookie auth reaches the dashboard and machines", async ({ page }) => {
  await registerAndLogin(page);
  await page.goto("/machines");
  await expect(page.getByRole("heading", { name: "Machines" })).toBeVisible();
  await page.getByPlaceholder("Search code or name").fill("M-102");
  await expect(page.getByText("M-102")).toBeVisible();
});

test("documents, assistant, and analytics routes render", async ({ page }) => {
  await registerAndLogin(page);
  await page.goto("/documents");
  await expect(page.getByRole("heading", { name: "Documents" })).toBeVisible();
  await page.goto("/assistant");
  await expect(page.getByRole("heading", { name: "Conversations" })).toBeVisible();
  await page.goto("/analytics?days=90");
  await expect(page.getByRole("heading", { name: "Analytics" })).toBeVisible();
  await expect(page.locator("#analytics-period")).toHaveValue("90");
});

test("M-102 detail route shows real failure history", async ({ page }) => {
  await registerAndLogin(page);
  await page.goto("/machines");
  await page.getByPlaceholder("Search code or name").fill("M-102");
  await page.getByRole("link", { name: "M-102" }).click();
  await expect(page).toHaveURL(/\/machines\/[^/]+$/);
  await expect(page.getByRole("heading", { name: "Conveyor 02" })).toBeVisible();
  await expect(page.getByRole("tab", { name: /Failures/ })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByText("Motor overheating").first()).toBeVisible();
});
