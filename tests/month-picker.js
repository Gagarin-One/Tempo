const { expect } = require("@playwright/test");
async function checkMonthPicker(page) {
  const open = page.getByRole("button", { name: "Открыть календарь" });
  const dialog = page.getByRole("dialog", { name: "Выбор даты" });
  const last = await page.locator(".dates a").last().getAttribute("href");
  const key = last.split("=")[1];
  await open.click();
  await expect(dialog).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await open.click();
  const next = dialog.locator('[data-step="1"]');
  for (let i = 0; i < 2 && (await next.isEnabled()); i++) await next.click();
  await expect(next).toBeDisabled();
  await expect(
    dialog.locator("[data-days] button:disabled").first(),
  ).toBeDisabled();
  expect(
    await dialog.evaluate((el) => el.scrollWidth - el.clientWidth),
  ).toBeLessThanOrEqual(1);
  await dialog.locator('[data-day="' + key + '"]').click();
  await expect(dialog).toBeHidden();
  await expect(page.locator(".dates [aria-current=date]")).toHaveAttribute(
    "href",
    last,
  );
  await expect(page.locator(".dates a").last()).toBeInViewport();
}
module.exports = { checkMonthPicker };
