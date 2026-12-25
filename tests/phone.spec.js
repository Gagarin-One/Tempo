const { test, expect } = require("@playwright/test");
const { baseURL } = require("./support");
test.use({ channel: "chrome", baseURL });
test("Телефон: набор, вставка, редактирование и проверка", async ({ page }) => {
  for (const path of ["/login/", "/register/"]) {
    await page.goto(path);
    const field = page.locator("[name=phone]");
    await expect(field).toHaveAttribute("placeholder", "+7 (___) ___-__-__");
    for (const value of [
      "9000000011",
      "89000000011",
      "79000000011",
      "+79000000011",
    ]) {
      await field.fill("");
      await field.pressSequentially(value);
      await expect(field).toHaveValue("+7 (900) 000-00-11");
    }
    for (const number of ["8125551234", "88125551234"]) {
      await field.fill("");
      await field.pressSequentially(number);
      await field.press("Tab");
      await expect(field).toHaveValue("+7 (812) 555-12-34");
      await field.fill(number);
      await field.press("Tab");
      await expect(field).toHaveValue("+7 (812) 555-12-34");
    }
    await field.fill("8 (900) 000 00 11");
    await expect(field).toHaveValue("+7 (900) 000-00-11");
    await field.press("Backspace");
    await expect(field).toHaveValue("+7 (900) 000-00-1");
    expect(await field.evaluate((e) => e.checkValidity())).toBe(false);
    await field.press("1");
    expect(await field.evaluate((e) => e.checkValidity())).toBe(true);
    await field.fill("123abc");
    expect(await field.evaluate((e) => e.checkValidity())).toBe(false);
    await field.fill("+790000000111");
    expect(await field.evaluate((e) => e.checkValidity())).toBe(false);
    await field.fill("+44 20 7946 0018");
    await expect(field).toHaveValue("+44 20 7946 0018");
  }
});
