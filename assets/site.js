(() => {
  "use strict";
  const menuButton = document.querySelector(".menu-toggle");
  const menu = document.querySelector(".mobile-nav");
  function closeMenu(restoreFocus = false) {
    menu.hidden = true;
    menuButton.setAttribute("aria-expanded", "false");
    if (restoreFocus) menuButton.focus();
  }
  menuButton.addEventListener("click", () => {
    const opening = menu.hidden;
    menu.hidden = !opening;
    menuButton.setAttribute("aria-expanded", String(opening));
  });
  menu.addEventListener("click", (event) => {
    if (event.target.closest("a")) closeMenu();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !menu.hidden) closeMenu(true);
  });
  document.addEventListener("click", (event) => {
    if (!menu.hidden && !event.target.closest(".site-header")) closeMenu();
  });
  window
    .matchMedia("(min-width: 801px)")
    .addEventListener("change", (event) => {
      if (event.matches) closeMenu();
    });

  const diagram = document.querySelector(".dependency-figure");
  const motionButton = document.querySelector(".diagram-motion");
  if (!diagram || !motionButton) return;
  let paused = false;
  motionButton.addEventListener("click", () => {
    paused = !paused;
    diagram.classList.toggle("diagram-paused", paused);
    motionButton.setAttribute("aria-pressed", String(paused));
    motionButton.setAttribute(
      "aria-label",
      paused ? motionButton.dataset.play : motionButton.dataset.pause,
    );
  });
})();
