import { expect, test } from "@playwright/test";

const CLAIM = "/api/claims/CLM-1003";

test("a handler watches the agent work and signs off a large payout", async ({
  page,
  request,
}) => {
  await page.goto("/claims/CLM-1003");
  await expect(page.getByText("hasn't worked on this claim yet")).toBeVisible();

  // The test plays the agent, so no model is called.
  await request.post(`${CLAIM}/start`);
  await request.post(`${CLAIM}/steps`, {
    data: { title: "Read the policy", detail: "" },
  });
  await expect(page.getByText("In progress")).toBeVisible();
  await expect(page.getByText("Read the policy")).toBeVisible();

  await request.post(`${CLAIM}/decision`, {
    data: {
      decision: "approve",
      payout: 3750,
      section: "7. Emergency Medical",
      reason: "The treatment was necessary. The deductible is $50.",
    },
  });
  const payment = await request.post(`${CLAIM}/payment`, {
    data: { amount: 3750 },
  });
  expect(payment.status()).toBe(409);
  await expect(page.getByText("Waiting for sign-off")).toBeVisible();

  await page.getByLabel("Signing off as").selectOption("Dana Whitfield");
  await page
    .getByRole("button", { name: "Sign off and pay $3,750.00" })
    .click();
  await expect(page.getByText("signed off by Dana Whitfield")).toBeVisible();
  await expect(page.getByText("Decided")).toBeVisible();
});

test("the instructions include the policy wording", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Instructions" }).click();
  await expect(
    page.getByRole("heading", {
      name: "Instructions for the UnderCover Agent",
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "10. How we work out your payment" }),
  ).toBeVisible();
});
