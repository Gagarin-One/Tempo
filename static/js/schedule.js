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
    if (group && !capacity.validity.valid) {
      $("#weekly").textContent = "Укажите от 2 до 1000 участников";
      return;
    }
    $("#weekly").textContent =
      total +
      " ч · мест за неделю " +
      total * (group ? Number(capacity.value) : 1);
  }
  editor.addEventListener("input", refresh);
  refresh();
}
