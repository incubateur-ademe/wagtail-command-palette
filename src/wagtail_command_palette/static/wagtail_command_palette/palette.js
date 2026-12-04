(() => {
  const dialog = document.getElementById("wcp");
  if (!dialog) return;
  const input = dialog.querySelector(".wcp__input");
  const results = dialog.querySelector(".wcp__results");
  const preview = dialog.querySelector(".wcp__preview");
  const DEBOUNCE_MS = 120;
  let controller;
  let timer;
  let previewUrl;

  const options = () => [...results.querySelectorAll("[role=option]")];
  const selected = () => results.querySelector("[aria-selected=true]");

  function select(option) {
    for (const o of options()) o.setAttribute("aria-selected", o === option);
    if (option) {
      input.setAttribute("aria-activedescendant", option.id);
      option.scrollIntoView({ block: "nearest" });
    } else {
      input.removeAttribute("aria-activedescendant");
    }
    const url = option?.dataset.preview;
    preview.hidden = !url;
    dialog.classList.toggle("wcp--preview", Boolean(url));
    if (url && url !== previewUrl) {
      previewUrl = url;
      // replace(), not src: previews must not pile up in the back button.
      preview.contentWindow.location.replace(url);
    }
  }

  async function load() {
    controller?.abort();
    controller = new AbortController();
    const url = `${dialog.dataset.url}?${new URLSearchParams({ q: input.value })}`;
    try {
      const response = await fetch(url, { signal: controller.signal });
      // A redirect is the login page: the session has ended.
      if (!response.ok || response.redirected) return;
      // HTML rendered and escaped by this package's own Django template.
      results.innerHTML = await response.text();
      select(options()[0]);
    } catch (error) {
      if (error.name !== "AbortError") throw error;
    }
  }

  document.addEventListener("keydown", (event) => {
    const isShortcut =
      event.key.toLowerCase() === "k" &&
      (event.metaKey || event.ctrlKey) &&
      !event.altKey &&
      !event.shiftKey;
    // In rich text, Cmd+K is Draftail's "add a link".
    if (!isShortcut || event.target.closest?.(".Draftail-Editor")) return;
    event.preventDefault();
    if (dialog.open) {
      dialog.close();
      return;
    }
    dialog.showModal();
    input.select();
    load();
  });

  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(load, DEBOUNCE_MS);
  });

  input.addEventListener("keydown", (event) => {
    const all = options();
    const index = all.indexOf(selected());
    if (event.key === "ArrowDown") select(all[(index + 1) % all.length]);
    else if (event.key === "ArrowUp") select(all.at(index - 1));
    else if (event.key === "Enter") selected()?.click();
    else return;
    event.preventDefault();
  });

  // mousemove, not mouseover: scrolling with the keyboard must not move the selection.
  results.addEventListener("mousemove", (event) => {
    const option = event.target.closest("[role=option]");
    if (option && option !== selected()) select(option);
  });

  // A result on the page being edited only changes the hash: close by hand.
  results.addEventListener("click", (event) => {
    if (event.target.closest("[role=option]")) dialog.close();
  });

  // A click on the backdrop lands on the dialog itself.
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
})();
