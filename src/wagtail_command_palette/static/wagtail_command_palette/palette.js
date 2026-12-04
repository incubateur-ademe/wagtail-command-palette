// The dialog, the fetching of results and their swapping in are Wagtail's
// (w-dialog, w-swap). What is left: the shortcut, and moving through results.
(() => {
  const options = () => [...document.querySelectorAll("#wcp-results [role=option]")];
  const selected = () => document.querySelector("#wcp-results [aria-selected=true]");
  let previewUrl;

  function select(option) {
    for (const o of options()) o.setAttribute("aria-selected", o === option);
    document.querySelector("#wcp input").setAttribute("aria-activedescendant", option?.id ?? "");
    option?.scrollIntoView({ block: "nearest" });
    const preview = document.getElementById("wcp-preview");
    const url = option?.dataset.preview;
    preview.hidden = !url;
    if (url && url !== previewUrl) {
      previewUrl = url;
      // replace(), not src: previews must not pile up in the back button.
      preview.contentWindow.location.replace(url);
    }
  }

  document.addEventListener("keydown", (event) => {
    const dialog = document.getElementById("wcp");
    const isShortcut =
      event.key.toLowerCase() === "k" &&
      (event.metaKey || event.ctrlKey) &&
      !event.altKey &&
      !event.shiftKey;
    // Not Wagtail's w-kbd: it would also fire in rich text, where Cmd+K is
    // Draftail's "add a link".
    if (isShortcut && !event.target.closest?.(".Draftail-Editor")) {
      event.preventDefault();
      const name = dialog.hasAttribute("aria-hidden") ? "show" : "hide";
      dialog.dispatchEvent(new CustomEvent(`w-dialog:${name}`));
      return;
    }
    if (!event.target.matches?.("#wcp input")) return;
    const all = options();
    const index = all.indexOf(selected());
    if (event.key === "ArrowDown") select(all[(index + 1) % all.length]);
    else if (event.key === "ArrowUp") select(all.at(index - 1));
    else if (event.key === "Enter") selected()?.click();
    else return;
    event.preventDefault();
  });

  // Arriving from the userbar of the site, whose links end with #command-palette. w-swap is
  // ready after the dialog around it, so both can act on the opening.
  document.addEventListener("w-swap:ready", (event) => {
    if (event.target.id === "wcp-results" && location.hash === "#command-palette") {
      document.getElementById("wcp").dispatchEvent(new CustomEvent("w-dialog:show"));
    }
  });

  // Over the site, the palette is alone in a frame, which goes when it closes.
  // Later, so that the click on a result has gone to its link first.
  document.addEventListener("w-dialog:hidden", (event) => {
    if (event.target.id === "wcp") setTimeout(() => window.frameElement?.remove());
  });

  document.addEventListener("w-swap:success", (event) => {
    if (event.target.id === "wcp-results") select(options()[0]);
  });

  // mousemove, not mouseover: scrolling with the keyboard must not move the selection.
  document.addEventListener("mousemove", (event) => {
    const option = event.target.closest?.("#wcp-results [role=option]");
    if (option && option !== selected()) select(option);
  });
})();
