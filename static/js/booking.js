const $ = (s) => document.querySelector(s);
if ($("#book")) initBooking();
function initBooking(scrollPosition) {
  const dates = $(".dates");
  const current = dates.querySelector("[aria-current=date]");
  dates.scrollLeft =
    scrollPosition ??
    current.offsetLeft - dates.clientWidth / 2 + current.offsetWidth / 2;
  enableDateScrolling(dates);
  document.querySelectorAll(".arrows button:not([data-calendar])").forEach(
    (btn, i) =>
      (btn.onclick = () =>
        dates.scrollBy({
          left: (i ? 1 : -1) * dates.clientWidth * 0.8,
          behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
            ? "instant"
            : "smooth",
        })),
  );
  function update() {
    const value = $("#book").elements.slot.value;
    const login = document.getElementById("calendar-login");
    if (login) {
      const url = new URL(login.href);
      url.searchParams.set(
        "day",
        new URL(current.href).searchParams.get("day"),
      );
      if (value) url.searchParams.set("slot", value);
      else url.searchParams.delete("slot");
      login.href = url.href;
    }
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
  const form = $("#book");
  const submit = form.querySelector("button.primary");
  let pending;
  form.addEventListener("submit", (event) => {
    if (pending) event.preventDefault();
  });
  dates.addEventListener("click", async (event) => {
    const link = event.target.closest("a");
    if (
      !link ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey ||
      event.altKey
    )
      return;
    event.preventDefault();
    pending?.abort();
    pending = new AbortController();
    const { signal } = pending;
    form.setAttribute("aria-busy", "true");
    submit.disabled = true;
    $(".slots").inert = true;
    $("#chosen").textContent = "Загружаем время…";
    try {
      const response = await fetch(link.href, { signal, cache: "no-store" });
      if (!response.ok) throw Error();
      const page = new DOMParser().parseFromString(
        await response.text(),
        "text/html",
      );
      if (signal.aborted || !form.isConnected) return;
      const next = page.querySelector("#book");
      if (!next || next.dataset.viewer !== form.dataset.viewer) {
        location.assign(link.href);
        return;
      }
      for (const field of fields) {
        if (form.elements[field] && next.elements[field])
          next.elements[field].value = form.elements[field].value;
      }
      const scroll = dates.scrollLeft;
      const focus = dates.contains(document.activeElement);
      form.replaceWith(next);
      history.replaceState(null, "", link.href);
      document.querySelector(".notice.error")?.remove();
      initBooking(scroll);
      if (focus)
        next
          .querySelector(".dates [aria-current=date]")
          .focus({ preventScroll: true });
    } catch {
      if (!signal.aborted && form.isConnected) location.assign(link.href);
    }
  });
}

function enableDateScrolling(dates) {
  // Native touch scrolling keeps platform momentum and accessibility gestures.
  let drag;
  dates.addEventListener("dragstart", (event) => event.preventDefault());
  dates.addEventListener("pointerdown", (event) => {
    if (event.pointerType !== "mouse" || event.button !== 0 || !event.isPrimary)
      return;
    drag = { id: event.pointerId, x: event.clientX, left: dates.scrollLeft };
  });
  dates.addEventListener("pointermove", (event) => {
    if (!drag || drag.id !== event.pointerId) return;
    if (!(event.buttons & 1)) {
      finish(event);
      return;
    }
    const distance = drag.x - event.clientX;
    if (!dates.hasPointerCapture(drag.id)) {
      if (Math.abs(distance) < 5) return;
      dates.setPointerCapture(drag.id);
      dates.classList.add("dragging");
    }
    dates.scrollLeft = drag.left + distance;
  });
  function finish(event) {
    if (drag?.id !== event.pointerId) return;
    drag = undefined;
    dates.classList.remove("dragging");
  }
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    dates.addEventListener(type, finish);
  }
  dates.addEventListener("pointerleave", (event) => {
    if (!dates.hasPointerCapture(event.pointerId)) finish(event);
  });
}
