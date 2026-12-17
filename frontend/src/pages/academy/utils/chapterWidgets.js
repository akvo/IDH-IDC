// Interactive parts of authored chapter HTML (Claude Design chapter pages).
// Chapter HTML is sanitised, so it cannot carry scripts; it declares widgets
// with data attributes instead and the learning page wires them up:
//
// - `data-go-screen="3"`: opens screen 3 of the chapter (1-based); with
//   `data-go-tab="key"` it also selects that tab on the screen
// - `data-flip`: flips the card; its `data-flip-inner` child rotates
// - `data-tabs`: a tab group; each `data-tab="key"` shows the
//   `data-tab-panel="key"` with the same key and hides the others. Tabs
//   before the selected one get `data-tab-past`, for step-by-step groups
//   (`data-tabs="steps"` or `"progress"`, styled by the learning page).
//   A `data-tabs="hover"` group also selects on hover, starts with no tab
//   selected and shows its `data-tab-panel=""` whenever none is.

const select = (tabs, key) => {
  let past = true;
  tabs.querySelectorAll("[data-tab]").forEach((tab) => {
    if (tab.closest("[data-tabs]") === tabs) {
      const selected = tab.getAttribute("data-tab") === key;
      past = past && !selected;
      tab.setAttribute("aria-selected", String(selected));
      tab.toggleAttribute("data-tab-past", past);
    }
  });
  tabs.querySelectorAll("[data-tab-panel]").forEach((panel) => {
    if (panel.closest("[data-tabs]") === tabs) {
      panel.hidden = panel.getAttribute("data-tab-panel") !== key;
    }
  });
};

const isHoverGroup = (tabs) => tabs.getAttribute("data-tabs") === "hover";

// Sets every tab group to its selected tab (first by default; none for a
// hover group) and every flip card to its front, with the roles assistive
// tech needs
export const initChapterWidgets = (root) => {
  root.querySelectorAll("[data-tabs]").forEach((tabs) => {
    const own = Array.from(tabs.querySelectorAll("[data-tab]")).filter(
      (tab) => tab.closest("[data-tabs]") === tabs
    );
    own.forEach((tab) => tab.setAttribute("role", "tab"));
    const selected =
      own.find((tab) => tab.getAttribute("aria-selected") === "true") ||
      (isHoverGroup(tabs) ? null : own[0]);
    select(tabs, selected ? selected.getAttribute("data-tab") : "");
  });
  root.querySelectorAll("[data-flip]").forEach((card) => {
    card.setAttribute("aria-pressed", "false");
  });
};

// Selects the tab with this key, if the content has one (a screen jump's
// `data-go-tab`)
export const selectChapterTab = (root, key) => {
  const tab = Array.from(root.querySelectorAll("[data-tab]")).find(
    (element) => element.getAttribute("data-tab") === key
  );
  const tabs = tab?.closest("[data-tabs]");
  if (tabs) {
    select(tabs, key);
  }
};

// Click handler for the chapter content; `goToScreen` takes a 0-based index
// and the key of a tab to select there, if any
export const handleChapterWidgetClick = (event, { goToScreen }) => {
  const target = event.target instanceof Element ? event.target : null;
  if (!target) {
    return;
  }
  const jump = target.closest("[data-go-screen]");
  if (jump) {
    const screen = Number(jump.getAttribute("data-go-screen"));
    if (Number.isInteger(screen) && screen > 0) {
      goToScreen(screen - 1, jump.getAttribute("data-go-tab"));
    }
    return;
  }
  const tab = target.closest("[data-tab]");
  const tabs = tab?.closest("[data-tabs]");
  if (tabs) {
    select(tabs, tab.getAttribute("data-tab"));
    return;
  }
  const card = target.closest("[data-flip]");
  if (card) {
    const flipped = card.getAttribute("aria-pressed") !== "true";
    card.setAttribute("aria-pressed", String(flipped));
  }
};

// Hover handler for the chapter content (mouseover and mouseout): a hover
// tab group selects the tab under the pointer and returns to its default
// panel when the pointer leaves the group's tabs
export const handleChapterWidgetHover = (event) => {
  const target = event.target instanceof Element ? event.target : null;
  const tab = target?.closest("[data-tab]");
  const tabs = tab?.closest("[data-tabs]");
  if (!tabs || !isHoverGroup(tabs)) {
    return;
  }
  if (event.type === "mouseover") {
    select(tabs, tab.getAttribute("data-tab"));
    return;
  }
  const next =
    event.relatedTarget instanceof Element ? event.relatedTarget : null;
  if (next?.closest("[data-tab]")?.closest("[data-tabs]") !== tabs) {
    select(tabs, "");
  }
};
