import { expect, test } from "@playwright/test";

test("the queue lists every claim and opens one", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("row")).toHaveCount(26);

  await page.getByRole("row", { name: "eaten by a giraffe" }).click();
  await expect(page).toHaveURL("/claims/CLM-1005");
  await expect(
    page.getByRole("heading", { name: "What happened" }),
  ).toBeVisible();
  await expect(page.getByText("UnderCover Premium")).toBeVisible();
});
