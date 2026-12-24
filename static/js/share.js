const $ = (s) => document.querySelector(s);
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
