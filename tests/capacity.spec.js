const { test, expect } = require("@playwright/test");
const { baseURL, person, checkWidths } = require("./support");
test.use({ channel: "chrome", baseURL });

test("Адаптивность, ошибки ввода, последнее место и возврат после отмены", async ({
  page,
  browser,
}, info) => {
  test.setTimeout(180000);
  const phone = "+7912" + String(Date.now()).slice(-6);
  const errors = [];
  function watch(p) {
    p.on("pageerror", (error) => errors.push(error.message));
    p.on("response", (response) => {
      if (response.status() >= 500) errors.push(response.url());
    });
  }
  watch(page);
  await page.goto("/");
  await checkWidths(page, "home", info);
  await page.getByText("Мои визиты").click();
  await page.locator("[name=phone]").fill(phone + "0");
  await page.locator("[name=code]").fill("0000");
  await page.locator("button.primary").click();
  await expect(page.getByText(/Номер не найден/)).toBeVisible();
  await checkWidths(page, "login", info);
  await page.locator("nav").getByText("Регистрация").click();
  await person(page, phone + "0", "Елена");
  await page.locator("[name=code]").fill("1111");
  await page.locator("button.primary").click();
  await expect(page.getByText(/Неверный код/)).toBeVisible();
  await checkWidths(page, "registration", info);
  await page.locator("[name=code]").fill("0000");
  await page.locator("button.primary").click();
  await page.getByText("В группе").click();
  await page.locator("[name=capacity]").fill("2");
  await checkWidths(page, "schedule", info);
  await page.getByText("Получить ссылку").click();
  await expect(page.locator("h1")).toHaveText("Елена Миронова");
  await checkWidths(page, "empty-studio", info);
  const url = await page.locator("#url").inputValue();
  const clients = [];
  let value;
  for (let i = 1; i <= 3; i++) {
    const p = await browser.newPage({
      baseURL,
      viewport: { width: 390, height: 844 },
    });
    clients.push(p);
    watch(p);
    await p.goto(url);
    await p.locator(".dates a").nth(1).click();
    await expect(p.locator(".dates a").nth(1)).toHaveAttribute(
      "aria-current",
      "date",
    );
    await p.locator(".slots span").first().click();
    const slot = await p.locator("[name=slot]:checked").inputValue();
    value ??= slot;
    expect(slot).toEqual(value);
    await person(p, phone + i, "Клиент " + i);
  }
  const [a, b, c] = clients;
  await checkWidths(a, "calendar", info);
  await a.locator("[name=code]").fill("1234");
  await a.getByText("Записаться →").click();
  await expect(a.getByText("Неверный код подтверждения.")).toBeVisible();
  await expect(a.locator("input[name=slot]:checked")).toHaveValue(value);
  await a.locator("[name=code]").fill("0000");
  const book = async (p) => {
    await p.getByText("Записаться →").click();
    await expect(p.locator("[data-cancel]")).toHaveCount(1);
  };
  await book(a);
  await book(b);
  await c.getByText("Записаться →").click();
  await expect(c.getByRole("alert")).toContainText("Последнее место");
  expect(
    (await c.locator("[name=phone]").inputValue()).replace(/[^+0-9]/g, ""),
  ).toEqual(phone + "3");
  const target = 'input[value="' + value + '"]';
  await expect(c.locator(target)).toHaveCount(0);
  await checkWidths(c, "conflict", info);
  await page.reload();
  await expect(page.locator(".occupancy")).toHaveText("Занято 2 из 2");
  await checkWidths(page, "studio", info);
  await checkWidths(a, "mine", info);
  await a.locator("[data-cancel] button").click();
  await checkWidths(a, "cancel", info);
  await a.getByText("Оставить").click();
  await expect(a.locator("[data-cancel]")).toHaveCount(1);
  await a.locator("[data-cancel] button").click();
  await a.getByText("Да, отменить").click();
  await expect(a.locator("[data-cancel]")).toHaveCount(0);
  await checkWidths(a, "history", info);
  await c.goto(url + "?day=" + value.slice(0, 10));
  await expect(c.locator(target + " + span")).toContainText("Свободно 1/2");
  await c.locator(target + " + span").click();
  await person(c, phone + "3", "Клиент 3");
  await book(c);
  await page.reload();
  await expect(page.locator(".attendee")).toHaveCount(2);
  await expect(page.locator("main")).not.toContainText(phone + "1");
  await page.goto("/c/00000000-0000-0000-0000-000000000000/");
  await expect(page.locator("h1")).toContainText("Страница не найдена");
  await checkWidths(page, "invalid-link", info);
  expect(errors).toEqual([]);
  for (const p of clients) await p.close();
});
