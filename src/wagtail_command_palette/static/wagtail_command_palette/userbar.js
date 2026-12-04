// Runs on the site, from the Wagtail userbar: shows the palette over the page,
// in a frame on an admin page that holds nothing else.
(() => {
  const link = document
    .querySelector("wagtail-userbar")
    ?.shadowRoot?.querySelector("[data-wcp-frame]");
  if (!link) return;

  function open() {
    if (document.getElementById("wcp-frame")) return;
    const frame = document.createElement("iframe");
    frame.id = "wcp-frame";
    frame.title = link.textContent.trim();
    frame.src = link.dataset.wcpFrame;
    // Above everything, the userbar included. The frame removes itself when
    // the palette closes (palette.js).
    Object.assign(frame.style, {
      position: "fixed",
      inset: "0",
      width: "100%",
      height: "100%",
      border: "0",
      zIndex: "2147483647",
    });
    document.body.append(frame);
    frame.focus();
  }

  link.addEventListener("click", (event) => {
    event.preventDefault();
    open();
  });

  document.addEventListener("keydown", (event) => {
    const isShortcut =
      event.key.toLowerCase() === "k" &&
      (event.metaKey || event.ctrlKey) &&
      !event.altKey &&
      !event.shiftKey;
    if (!isShortcut) return;
    event.preventDefault();
    open();
  });
})();
