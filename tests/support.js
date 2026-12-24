const { expect } = require("@playwright/test");
const baseURL = process.env.TEMPO_URL || "http://127.0.0.1:8086";

async function person(page, phone, name) {
  await page.locator("[name=first_name]").fill(name);
  await page.locator("[name=last_name]").fill("Миронова");
  await page.locator("[name=phone]").fill(phone);
  await page.locator("[name=code]").fill("0000");
}

async function checkWidths(page, name, info) {
  const initial = page.viewportSize();
  for (const width of [320, 390, 620, 768, 861, 1024, 1440, 1920]) {
    await page.setViewportSize({ width, height: width < 620 ? 844 : 960 });
    const issues = await page.evaluate(async () => {
      await document.fonts.ready;
      await new Promise((resolve) =>
        requestAnimationFrame(() => requestAnimationFrame(resolve)),
      );
      const root =
        document.querySelector("dialog[open]") || document.documentElement;
      const failures = [
        root,
        ...root.querySelectorAll(
          "header,nav,footer,.panel,.item,.dayrow,.actions,.between,.switch,.slots,.fields,button",
        ),
      ]
        .filter((el) => el.clientWidth && el.scrollWidth > el.clientWidth + 2)
        .map((el) => el.className || el.nodeName);
      const cards = [...document.querySelectorAll("#book > .panel")];
      if (
        cards.length === 2 &&
        innerWidth > 860 &&
        cards[0].offsetHeight !== cards[1].offsetHeight
      )
        failures.push("booking card heights");
      if (cards.some((card) => card.scrollHeight > card.clientHeight + 1))
        failures.push("booking card overflow");
      return failures;
    });
    expect.soft(issues, name + " at " + width).toEqual([]);
    if (process.env.TEMPO_PREVIEW)
      await page.screenshot({
        path: info.outputPath(name + "-" + width + ".png"),
        fullPage: true,
        animations: "disabled",
        caret: "hide",
      });
  }
  await page.setViewportSize(initial);
}
module.exports = { baseURL, person, checkWidths };
