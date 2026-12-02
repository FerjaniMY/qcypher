(() => {
  const form = document.querySelector(".contact-form");
  if (!form) return;

  const button = form.querySelector("button[type=submit]");
  const status = form.querySelector(".form-status");
  const label = button.textContent;
  const message = form.elements.message;
  const blankMessage = document.documentElement.lang === "de"
    ? "Bitte geben Sie eine Nachricht ein."
    : "Please enter a message.";

  let previousBody;
  let requestId;

  form.addEventListener("input", () => {
    message.setCustomValidity("");
    status.textContent = "";
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.disabled) return;
    if (!message.value.trim()) {
      message.setCustomValidity(blankMessage);
      message.reportValidity();
      return;
    }
    const fields = new URLSearchParams(new FormData(form));
    const body = fields.toString();
    if (body !== previousBody) {
      requestId = globalThis.crypto?.randomUUID?.();
      previousBody = body;
    }
    if (requestId) fields.set("request_id", requestId);

    button.disabled = true;
    button.textContent = form.dataset.sending;
    status.textContent = "";
    try {
      const response = await fetch(form.action, {
        method: "POST", body: fields, headers: { Accept: "application/json" },
        signal: globalThis.AbortSignal?.timeout?.(20000)
      });
      if (!response.ok || (await response.json()).received !== true) {
        throw new Error("Request not confirmed");
      }
      // Preserve any new details typed while the previous request was in flight.
      if (new URLSearchParams(new FormData(form)).toString() === body) form.reset();
      previousBody = undefined;
      status.textContent = form.dataset.success;
    } catch {
      status.textContent = form.dataset.error;
    } finally {
      button.disabled = false;
      button.textContent = label;
    }
  });
})();
