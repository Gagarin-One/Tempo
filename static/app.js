const $ = (s) => document.querySelector(s);
const editor = $("#schedule");
if (editor) {
  function refresh() {
    const group = editor.elements.mode.value === "group";
    $("#limit").hidden = !group;
    const capacity = editor.elements.capacity;
    capacity.disabled = !group;
    capacity.required = group;
    let total = 0;
    for (const row of editor.querySelectorAll(".dayrow")) {
      const [active, a, b] = row.querySelectorAll("input");
      a.disabled = b.disabled = !active.checked;
      if (active.checked)
        total +=
          Math.max(
            0,
            Math.floor((b.valueAsNumber - a.valueAsNumber) / 3600000),
          ) || 0;
    }
    $("#weekly").textContent =
      total +
      " ч · мест за неделю " +
      total * (group ? Number(capacity.value) : 1);
  }
  editor.addEventListener("input", refresh);
  refresh();
}
$("#copy")?.addEventListener("click", async (e) => {
  const button = e.currentTarget;
  try {
    await navigator.clipboard.writeText($("#url").value);
    button.textContent = "Скопировано ✓";
  } catch {
    $("#url").select();
    button.textContent = "Скопируйте ссылку";
  }
  setTimeout(() => (button.textContent = "Скопировать"), 2500);
});
if ($("#book")) initBooking();
function initBooking() {
  const dates = $(".dates");
  const current = $("[aria-current=date]");
  dates.scrollLeft =
    current.offsetLeft - dates.clientWidth / 2 + current.offsetWidth / 2;
  document.querySelectorAll(".arrows button").forEach(
    (btn, i) =>
      (btn.onclick = () =>
        dates.scrollBy({
          left: (i ? 1 : -1) * dates.clientWidth * 0.8,
          behavior: "smooth",
        })),
  );
  function update() {
    const value = $("#book").elements.slot.value;
    if (value)
      $("#chosen").textContent =
        value.slice(-5) +
        " – " +
        String(Number(value.slice(-5, -3)) + 1).padStart(2, "0") +
        value.slice(-3);
  }
  update();
  $(".slots").onchange = update;
  const fields = ["first_name", "last_name", "phone", "code"];
  dates.addEventListener("click", async (e) => {
    const a = e.target.closest("a");
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    const old = $("#book");
    const req = Symbol();
    old.latest = req;
    try {
      const response = await fetch(a.href);
      if (!response.ok) throw Error();
      const page = new DOMParser().parseFromString(
        await response.text(),
        "text/html",
      );
      const next = page.querySelector("#book");
      if (!next || !old.isConnected || old.latest !== req) throw Error();
      for (const field of fields)
        if (old.elements[field] && next.elements[field])
          next.elements[field].value = old.elements[field].value;
      const scroll = dates.scrollLeft;
      old.replaceWith(next);
      history.replaceState(null, "", a.href);
      $("#book .dates").scrollLeft = scroll;
      document.querySelector(".notice.error")?.remove();
      initBooking();
    } catch {
      if (old.isConnected && old.latest === req) location.assign(a.href);
    }
  });
}
const dialog = $("dialog");
if (dialog)
  for (const form of document.querySelectorAll("[data-cancel]")) {
    form.onsubmit = (e) => {
      e.preventDefault();
      dialog.querySelector("p").textContent = form.dataset.cancel;
      dialog.querySelector(".secondary").onclick = () => dialog.close();
      dialog.querySelector(".primary").onclick = () => form.submit();
      dialog.showModal();
    };
  }
