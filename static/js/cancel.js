const $ = (s) => document.querySelector(s);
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
