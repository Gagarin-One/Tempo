// Use the server's list of available dates, even across a time-zone or year boundary.
const title = new Intl.DateTimeFormat("ru-RU", {
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});
const iso = (date) => date.toISOString().slice(0, 10);

function openCalendar(form) {
  const dialog = form.querySelector(".month-picker");
  const strip = form.querySelector(".dates");
  const links = new Map(
    [...strip.querySelectorAll("a")].map((link) => [
      new URL(link.href).searchParams.get("day"),
      link,
    ]),
  );
  const keys = [...links.keys()];
  const selected = keys.find((key) =>
    links.get(key).hasAttribute("aria-current"),
  );
  const month = (key) => new Date(key.slice(0, 7) + "-01T00:00:00Z");
  const cursor = month(selected);
  const first = month(keys[0]);
  const last = month(keys.at(-1));
  const days = dialog.querySelector("[data-days]");
  function render() {
    dialog.querySelector("strong").textContent = title.format(cursor);
    dialog.querySelector('[data-step="-1"]').disabled = cursor <= first;
    dialog.querySelector('[data-step="1"]').disabled = cursor >= last;
    days.replaceChildren();
    const date = new Date(cursor);
    while (date.getUTCMonth() === cursor.getUTCMonth()) {
      const key = iso(date);
      const link = links.get(key);
      const cell = document.createElement("button");
      cell.type = "button";
      cell.textContent = date.getUTCDate();
      if (date.getUTCDate() === 1)
        cell.style.gridColumnStart = ((date.getUTCDay() + 6) % 7) + 1;
      cell.disabled = !link;
      if (link) {
        cell.setAttribute("aria-label", link.getAttribute("aria-label"));
        cell.dataset.day = key;
        if (key === selected) cell.setAttribute("aria-current", "date");
      }
      days.append(cell);
      date.setUTCDate(date.getUTCDate() + 1);
    }
  }
  dialog.onclick = (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.hasAttribute("data-close")) dialog.close();
    if (button.dataset.step) {
      cursor.setUTCMonth(cursor.getUTCMonth() + Number(button.dataset.step));
      render();
      if (button.disabled) dialog.querySelector("[data-day]")?.focus();
    }
    if (button.dataset.day) {
      const link = links.get(button.dataset.day);
      dialog.close();
      strip.scrollLeft =
        link.offsetLeft - (strip.clientWidth - link.offsetWidth) / 2;
      link.focus({ preventScroll: true });
      if (button.dataset.day !== selected) link.click();
    }
  };
  render();
  dialog.showModal();
  days.querySelector("[aria-current]")?.focus();
}
document.addEventListener("click", (event) => {
  const trigger = event.target.closest("[data-calendar]");
  if (trigger) openCalendar(trigger.form);
});
