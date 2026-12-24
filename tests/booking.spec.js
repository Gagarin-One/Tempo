const { test, expect } = require("@playwright/test");
const baseURL = process.env.TEMPO_URL || "http://127.0.0.1:8086";
test.use({ channel: "chrome", baseURL });
test("Администраторы, запись с телефона, повторный вход и отмена", async ({
  browser,
  page,
}, info) => {
  test.setTimeout(80000);
  const phone = "+790" + String(Date.now()).slice(-8);
  const person = async (p, num, name) => {
    await p.locator("[name=first_name]").fill(name);
    await p.locator("[name=last_name]").fill("Миронова");
    await p.locator("[name=phone]").fill(num);
    await p.locator("[name=code]").fill("0000");
  };
  async function check(p, name) {
    await p.evaluate(() => document.fonts.ready);
    expect(
      await p.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      ),
    ).toBeLessThanOrEqual(0);
    await p.screenshot({
      path: info.outputPath(name + ".png"),
      fullPage: true,
    });
  }
  await page.setViewportSize({ width: 1440, height: 940 });
  await page.goto("/");
  await check(page, "home");
  const calendars = [];
  for (const [i, title] of ["Atelier Forma", "Студия Мягкий свет"].entries()) {
    await page.goto("/register/");
    await person(page, phone.slice(0, -1) + i, "Мария");
    await page.locator("[name=business]").fill(title);
    await page.getByText("Настроить расписание").click();
    await expect(page.locator("h1")).toHaveText("Расписание");
    await expect(page.locator("#limit")).toBeHidden();
    if (!i) {
      await page.getByText("В группе").click();
      await page.locator("[name=capacity]").fill("2");
    }
    await check(page, "schedule" + i);
    await page.getByText("Получить ссылку").click();
    await expect(page.locator("h1")).toHaveText(title);
    calendars.push(await page.locator("#url").inputValue());
    await check(page, "studio");
    await page.getByText("Выйти").click();
  }
  expect(calendars[0]).not.toBe(calendars[1]);
  const p = await browser.newPage({
    baseURL,
    viewport: { width: 390, height: 844 },
  });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  const num = phone.slice(0, -1) + "7";
  for (const [i, url] of calendars.entries()) {
    await p.goto(url);
    if (!i) await person(p, num, "Анна");
    await p.locator(".dates a").nth(1).click();
    await expect(p.locator(".dates a").nth(1)).toHaveAttribute(
      "aria-current",
      "date",
    );
    await p.locator(".slots span").first().click();
    if (!i) {
      await expect(p.locator("[name=phone]")).toHaveValue(num);
      await check(p, "mobile");
      await page.goto(url);
      await page.locator(".slots span").first().click();
      await check(page, "calendar");
    }
    await p.getByText("Записаться →").click();
    await expect(p.locator(".notice")).toContainText("Вы записаны");
  }
  await p.getByText("Выйти").click();
  await p.goto("/login/");
  await p.locator("[name=phone]").fill(num);
  await p.locator("[name=code]").fill("0000");
  await p.locator("button.primary").click();
  await expect(p.locator("[data-cancel]")).toHaveCount(2);
  await check(p, "mine");
  await p.locator("[data-cancel] button").first().click();
  await p.getByText("Да, отменить").click();
  await expect(p.locator("[data-cancel]")).toHaveCount(1);
  await expect(p.locator(".notice")).toContainText("отменена");
  expect(errors).toEqual([]);
  await p.close();
  await page.goto("/login/");
  await page.locator("[name=phone]").fill(phone.slice(0, -1) + "1");
  await page.locator("[name=code]").fill("0000");
  await page.locator("button.primary").click();
  await expect(page.locator("#url")).toHaveValue(calendars[1]);
  await page.getByText("Изменить").click();
  for (const width of [320, 390, 768, 870, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await check(page, "schedule-" + width);
  }
  await page.locator("[name=from0]").fill("17:30");
  await page.getByText("Сохранить изменения").click();
  await expect(page.getByRole("alert")).toContainText("не короче часа");
  await page.locator("[name=from0]").fill("09:00");
  await page.getByText("Сохранить изменения").click();
  await expect(page.locator("#url")).toHaveValue(calendars[1]);
});
