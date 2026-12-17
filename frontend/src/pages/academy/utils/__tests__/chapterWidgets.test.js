import {
  handleChapterWidgetClick,
  handleChapterWidgetHover,
  initChapterWidgets,
  selectChapterTab,
} from "../chapterWidgets";

const mount = (html) => {
  const root = document.createElement("div");
  root.innerHTML = html;
  document.body.appendChild(root);
  return root;
};

const click = (root, selector, goToScreen = jest.fn()) => {
  const target = root.querySelector(selector);
  handleChapterWidgetClick({ target }, { goToScreen });
  return goToScreen;
};

const tabsHtml = `
  <div data-tabs>
    <button type="button" data-tab="a"><span data-tab-number>1</span> A</button>
    <button type="button" data-tab="b">B</button>
    <div data-tab-panel="a">Panel A</div>
    <div data-tab-panel="b" style="display:flex">Panel B</div>
  </div>`;

describe("chapter widgets", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  describe("tabs", () => {
    it("selects the first tab and shows only its panel", () => {
      const root = mount(tabsHtml);
      initChapterWidgets(root);

      const [a, b] = root.querySelectorAll("[data-tab]");
      expect(a).toHaveAttribute("role", "tab");
      expect(a).toHaveAttribute("aria-selected", "true");
      expect(b).toHaveAttribute("aria-selected", "false");
      expect(root.querySelector('[data-tab-panel="a"]').hidden).toBe(false);
      expect(root.querySelector('[data-tab-panel="b"]').hidden).toBe(true);
    });

    it("keeps an authored selection", () => {
      const root = mount(
        tabsHtml.replace('data-tab="b"', 'data-tab="b" aria-selected="true"')
      );
      initChapterWidgets(root);

      expect(root.querySelector('[data-tab-panel="b"]').hidden).toBe(false);
      expect(root.querySelector('[data-tab-panel="a"]').hidden).toBe(true);
    });

    it("switches panels on click, also from inside a tab", () => {
      const root = mount(tabsHtml);
      initChapterWidgets(root);

      click(root, '[data-tab="b"]');
      expect(root.querySelector('[data-tab-panel="b"]').hidden).toBe(false);
      expect(root.querySelector('[data-tab-panel="a"]').hidden).toBe(true);

      click(root, "[data-tab-number]");
      expect(root.querySelector('[data-tab="a"]')).toHaveAttribute(
        "aria-selected",
        "true"
      );
      expect(root.querySelector('[data-tab-panel="a"]').hidden).toBe(false);
    });

    it("marks the tabs before the selected one as past", () => {
      const root = mount(`
        <div data-tabs="steps">
          <button data-tab="1">1</button>
          <button data-tab="2">2</button>
          <button data-tab="3">3</button>
        </div>`);
      initChapterWidgets(root);
      const past = () =>
        Array.from(root.querySelectorAll("[data-tab]")).map((tab) =>
          tab.hasAttribute("data-tab-past")
        );

      expect(past()).toEqual([false, false, false]);
      click(root, '[data-tab="3"]');
      expect(past()).toEqual([true, true, false]);
      click(root, '[data-tab="2"]');
      expect(past()).toEqual([true, false, false]);
    });

    it("keeps nested tab groups independent", () => {
      const root = mount(`
        <div data-tabs id="outer">
          <button data-tab="x">X</button>
          <div data-tab-panel="x">
            <div data-tabs id="inner">
              <button data-tab="x">Inner X</button>
              <button data-tab="y">Inner Y</button>
              <div data-tab-panel="x">Inner panel X</div>
              <div data-tab-panel="y">Inner panel Y</div>
            </div>
          </div>
        </div>`);
      initChapterWidgets(root);

      click(root, '#inner [data-tab="y"]');
      expect(root.querySelector('#outer > [data-tab-panel="x"]').hidden).toBe(
        false
      );
      expect(root.querySelector('#inner [data-tab-panel="y"]').hidden).toBe(
        false
      );
      expect(root.querySelector('#inner [data-tab-panel="x"]').hidden).toBe(
        true
      );
    });
  });

  describe("hover tabs", () => {
    const hoverHtml = `
      <div data-tabs="hover">
        <div id="bar">
          <button data-tab="diet"><span id="diet-label">Diet</span></button>
          <button data-tab="house">Housing</button>
        </div>
        <div data-tab-panel="">Hover a part</div>
        <div data-tab-panel="diet">Diet panel</div>
        <div data-tab-panel="house">Housing panel</div>
      </div>`;
    const visible = (root) =>
      Array.from(root.querySelectorAll("[data-tab-panel]"))
        .filter((panel) => !panel.hidden)
        .map((panel) => panel.textContent);
    const hover = (type, target, relatedTarget = null) =>
      handleChapterWidgetHover({ type, target, relatedTarget });

    it("starts on the default panel with no tab selected", () => {
      const root = mount(hoverHtml);
      initChapterWidgets(root);

      expect(visible(root)).toEqual(["Hover a part"]);
      expect(root.querySelector('[aria-selected="true"]')).toBeNull();
    });

    it("selects on hover and returns to the default when leaving", () => {
      const root = mount(hoverHtml);
      initChapterWidgets(root);
      const diet = root.querySelector("#diet-label");
      const house = root.querySelector('[data-tab="house"]');

      hover("mouseover", diet);
      expect(visible(root)).toEqual(["Diet panel"]);
      // Moving between parts keeps a part selected
      hover("mouseout", diet, house);
      expect(visible(root)).toEqual(["Diet panel"]);
      hover("mouseover", house);
      expect(visible(root)).toEqual(["Housing panel"]);
      hover("mouseout", house, root.querySelector("#bar"));
      expect(visible(root)).toEqual(["Hover a part"]);
    });

    it("selects on click for touch screens", () => {
      const root = mount(hoverHtml);
      initChapterWidgets(root);

      click(root, '[data-tab="house"]');
      expect(visible(root)).toEqual(["Housing panel"]);
    });

    it("leaves other tab groups alone on hover", () => {
      const root = mount(tabsHtml);
      initChapterWidgets(root);

      hover("mouseover", root.querySelector('[data-tab="b"]'));
      expect(root.querySelector('[data-tab-panel="a"]').hidden).toBe(false);
      hover("mouseout", root.querySelector('[data-tab="a"]'));
      expect(root.querySelector('[data-tab-panel="a"]').hidden).toBe(false);
    });
  });

  describe("flip cards", () => {
    it("starts on the front and flips back and forth", () => {
      const root = mount(
        '<button data-flip><div data-flip-inner><span id="front">Q</span></div></button>'
      );
      initChapterWidgets(root);
      const card = root.querySelector("[data-flip]");
      expect(card).toHaveAttribute("aria-pressed", "false");

      click(root, "#front");
      expect(card).toHaveAttribute("aria-pressed", "true");
      click(root, "#front");
      expect(card).toHaveAttribute("aria-pressed", "false");
    });
  });

  describe("screen jumps", () => {
    it("opens the given screen, counted from 1", () => {
      const root = mount(
        '<button data-go-screen="3"><span id="label">Question 2</span></button>'
      );

      expect(click(root, "#label")).toHaveBeenCalledWith(2, null);
    });

    it("passes the tab to open with the screen", () => {
      const root = mount(
        '<button data-go-screen="4" data-go-tab="side1">Purchasing</button>'
      );

      expect(click(root, "button")).toHaveBeenCalledWith(3, "side1");
    });

    it("selects a tab by key", () => {
      const root = mount(tabsHtml);
      initChapterWidgets(root);

      selectChapterTab(root, "b");
      expect(root.querySelector('[data-tab-panel="b"]').hidden).toBe(false);
      expect(root.querySelector('[data-tab-panel="a"]').hidden).toBe(true);
      // Unknown keys leave the selection alone
      selectChapterTab(root, "missing");
      expect(root.querySelector('[data-tab-panel="b"]').hidden).toBe(false);
    });

    it.each(["0", "x", "1.5", ""])("ignores an invalid screen %p", (value) => {
      const root = mount(`<button data-go-screen="${value}">Go</button>`);

      expect(click(root, "button")).not.toHaveBeenCalled();
    });
  });

  it("ignores clicks outside widgets", () => {
    const root = mount("<p>Plain text</p>");

    expect(click(root, "p")).not.toHaveBeenCalled();
    expect(() =>
      handleChapterWidgetClick({ target: null }, { goToScreen: jest.fn() })
    ).not.toThrow();
  });
});
