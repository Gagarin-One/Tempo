const { expect } = require("@playwright/test");
async function checkDateDrag(page) {
  const strip = page.locator(".dates");
  const position = () => strip.evaluate((el) => el.scrollLeft);
  const selected = () =>
    strip.locator("[aria-current=date]").getAttribute("href");
  const original = await selected();
  const { x, y, width, height } = await strip.boundingBox();
  const drag = async (start, end) => {
    await page.mouse.move(x + width * start, y + height / 2);
    await page.mouse.down();
    await page.mouse.move(x + width * end, y + height / 2, { steps: 10 });
    await page.mouse.up();
  };
  await drag(0.78, 0.22);
  expect(await position()).toBeGreaterThan(width * 0.4);
  await expect(strip).not.toHaveClass(/dragging/);
  await drag(0.22, 0.78);
  expect(await position()).toBeLessThan(3);
  expect(await selected()).toBe(original);
  await expect(page.locator("#book")).not.toHaveAttribute("aria-busy", "true");
}
module.exports = { checkDateDrag };
