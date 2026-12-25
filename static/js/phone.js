const selector = 'input[type="tel"][name="phone"]';

function format(input, finalize = false) {
  const raw = input.value.trim();
  input.setCustomValidity("");
  if (!raw) {
    input.value = "";
    return;
  }
  if (!/^\+?[\d\s().–—-]*$/.test(raw)) {
    input.setCustomValidity("Введите номер без букв и добавочных цифр.");
    return;
  }
  if (raw.startsWith("+") && !raw.startsWith("+7")) return;
  const digits = raw.replace(/\D/g, "");
  // A leading 8 or 7 can also belong to a ten-digit area code.
  const ambiguous = !raw.startsWith("+") && /^[78]/.test(digits);
  if (ambiguous && digits.length <= 10 && !finalize) {
    if (digits.length < 10) input.setCustomValidity("Введите номер полностью.");
    return;
  }
  if (ambiguous && digits.length < 10) {
    input.setCustomValidity("Введите номер полностью.");
    return;
  }
  const prefix = raw.startsWith("+7") || (ambiguous && digits.length === 11);
  const local = digits.slice(prefix ? 1 : 0);
  if (local.length > 10) {
    input.setCustomValidity("После +7 должно быть 10 цифр.");
    return;
  }
  if (local.length < 10) input.setCustomValidity("Введите 10 цифр после +7.");
  let formatted = "+7";
  if (local) formatted += " (" + local.slice(0, 3);
  if (local.length > 3) formatted += ") " + local.slice(3, 6);
  if (local.length > 6) formatted += "-" + local.slice(6, 8);
  if (local.length > 8) formatted += "-" + local.slice(8);
  const pos = input.selectionStart;
  const remaining = input.value.slice(pos).replace(/\D/g, "").length;
  input.value = formatted;
  let index = formatted.length;
  for (let n = 0; index > 0 && n < remaining; ) {
    if (/\d/.test(formatted[--index])) n++;
  }
  input.setSelectionRange(index, index);
}

document.querySelectorAll(selector).forEach((input) => format(input, true));
document.addEventListener("focusout", (event) => {
  if (event.target.matches(selector)) format(event.target, true);
});
document.addEventListener("input", (event) => {
  if (event.target.matches(selector) && !event.isComposing)
    format(event.target);
});
document.addEventListener("beforeinput", (event) => {
  const input = event.target;
  if (!input.matches(selector) || input.selectionStart !== input.selectionEnd)
    return;
  const pos = input.selectionStart;
  if (event.inputType === "deleteContentBackward") {
    if (input.value === "+7") {
      event.preventDefault();
      input.value = "";
      format(input);
      return;
    }
    const punctuation =
      input.value.slice(0, pos).match(/\D+$/)?.[0].length || 0;
    if (punctuation)
      input.setSelectionRange(Math.max(0, pos - punctuation - 1), pos);
  } else if (event.inputType === "deleteContentForward") {
    const punctuation = input.value.slice(pos).match(/^\D+/)?.[0].length || 0;
    if (punctuation) input.setSelectionRange(pos, pos + punctuation + 1);
  }
});
