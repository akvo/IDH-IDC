import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router-dom";
import ChapterScreen from "../ChapterScreen";
import { ChapterNavigation } from "../ChapterNavigation";
import { hasChapterContent, loadChapterContent } from "..";

const Location = () => {
  const { pathname, search } = useLocation();
  return <output data-testid="location">{pathname + search}</output>;
};

const renderScreen = (content, navigation = {}) => {
  const goToScreen = jest.fn();
  const result = render(
    <MemoryRouter initialEntries={["/academy/modules/1"]}>
      <ChapterNavigation.Provider
        value={{ goToScreen, initialTab: null, ...navigation }}
      >
        <ChapterScreen screen={{ label: "Screen", ...content }} />
      </ChapterNavigation.Provider>
      <Location />
    </MemoryRouter>
  );
  return { goToScreen, ...result };
};

const tab = (key, text) => ({ type: "tab", key, text });
const panel = (key, text) => ({ type: "panel", key, text });

describe("ChapterScreen", () => {
  it("renders boxes with token classes and layout", () => {
    renderScreen({
      layout: { padding: "24px 25px" },
      children: [
        {
          type: "box",
          as: "h2",
          size: 26,
          weight: 800,
          tracking: "tight",
          text: "Global urgency",
        },
        {
          type: "box",
          as: "p",
          size: 16.5,
          line: 1.55,
          color: "muted",
          surface: "accentSoft",
          border: "line",
          radius: "round",
          layout: { gap: "8px" },
          children: ["Two ", { type: "box", as: "strong", text: "levels" }],
        },
      ],
    });

    const heading = screen.getByRole("heading", {
      level: 2,
      name: "Global urgency",
    });
    expect(heading).toHaveClass("ct-fs-26", "ct-fw-800", "ct-ls-tight");
    const text = screen.getByText(/Two/);
    expect(text.tagName).toBe("P");
    expect(text).toHaveClass(
      "ct-fs-16_5",
      "ct-lh-1_55",
      "ct-color-muted",
      "ct-bg-accentSoft",
      "ct-b-line",
      "ct-r-round"
    );
    expect(text).toHaveStyle({ gap: "8px" });
    expect(screen.getByText("levels").tagName).toBe("STRONG");
    expect(screen.getByRole("region", { name: "Screen" })).toHaveStyle({
      padding: "24px 25px",
    });
  });

  it("renders images, svg and links, keeping only safe hrefs", () => {
    renderScreen({
      children: [
        { type: "image", src: "/academy-content/icons/a.png", alt: "Chart" },
        { type: "image", src: "javascript:alert(1)", alt: "Unsafe image" },
        {
          type: "svg",
          as: "svg",
          attrs: { viewBox: "0 0 20 20", "aria-hidden": "true" },
          children: [{ type: "svg", as: "path", attrs: { d: "M0 0h1" } }],
        },
        { type: "link", href: "/academy/modules/3?chapter=4", text: "Inner" },
        {
          type: "link",
          href: "https://example.org",
          external: true,
          text: "Outer",
        },
        {
          type: "link",
          href: "mailto:livingincome@isealalliance.org",
          text: "Mail",
        },
        { type: "link", href: "javascript:alert(1)", text: "Unsafe" },
      ],
    });

    expect(screen.getByRole("img", { name: "Chart" })).toHaveAttribute(
      "src",
      "/academy-content/icons/a.png"
    );
    expect(screen.queryByRole("img", { name: "Unsafe image" })).toBeNull();
    expect(document.querySelector("svg path")).toHaveAttribute("d", "M0 0h1");
    const inner = screen.getByRole("link", { name: "Inner" });
    expect(inner).toHaveAttribute("href", "/academy/modules/3?chapter=4");
    expect(inner).not.toHaveAttribute("target");
    expect(screen.getByRole("link", { name: "Mail" })).toHaveAttribute(
      "href",
      "mailto:livingincome@isealalliance.org"
    );
    const outer = screen.getByRole("link", { name: "Outer" });
    expect(outer).toHaveAttribute("target", "_blank");
    expect(outer).toHaveAttribute("rel", "noopener noreferrer");
    expect(screen.queryByRole("link", { name: "Unsafe" })).toBeNull();
    expect(screen.getByText("Unsafe").tagName).toBe("SPAN");
  });

  describe("tabs", () => {
    const group = (variant, extra = []) => ({
      type: "tabs",
      variant,
      children: [
        {
          type: "box",
          role: "tablist",
          children: [tab("a", "A"), tab("b", "B"), tab("c", "C")],
        },
        ...extra,
        panel("a", "Panel A"),
        panel("b", "Panel B"),
        panel("c", "Panel C"),
      ],
    });

    it("shows the first tab's panel and switches on click", () => {
      renderScreen({ children: [group("default")] });

      expect(screen.getByRole("tab", { name: "A" })).toHaveAttribute(
        "aria-selected",
        "true"
      );
      expect(screen.getByRole("tabpanel")).toHaveTextContent("Panel A");
      fireEvent.click(screen.getByRole("tab", { name: "C" }));
      expect(screen.getByRole("tabpanel")).toHaveTextContent("Panel C");
      expect(screen.queryByText("Panel A")).toBeNull();
      // Earlier tabs are marked for step-by-step groups
      expect(screen.getByRole("tab", { name: "A" })).toHaveClass(
        "chapter-tab--past"
      );
      expect(screen.getByRole("tab", { name: "C" })).not.toHaveClass(
        "chapter-tab--past"
      );
    });

    it("opens on the tab a screen jump asked for", () => {
      renderScreen({ children: [group("steps")] }, { initialTab: "b" });

      expect(screen.getByRole("tab", { name: "B" })).toHaveAttribute(
        "aria-selected",
        "true"
      );
      expect(document.querySelector(".chapter-tabs--steps")).not.toBeNull();
    });

    it("selects on hover in a hover group and resets on leaving", () => {
      renderScreen({ children: [group("hover", [panel("", "Hover a part")])] });

      expect(screen.getByRole("tabpanel")).toHaveTextContent("Hover a part");
      fireEvent.mouseEnter(screen.getByRole("tab", { name: "B" }));
      expect(screen.getByRole("tabpanel")).toHaveTextContent("Panel B");
      // Moving straight onto another part selects that part
      fireEvent.mouseLeave(screen.getByRole("tab", { name: "B" }), {
        relatedTarget: screen.getByRole("tab", { name: "C" }),
      });
      expect(screen.getByRole("tabpanel")).toHaveTextContent("Panel C");
      fireEvent.mouseLeave(screen.getByRole("tab", { name: "C" }), {
        relatedTarget: document.body,
      });
      expect(screen.getByRole("tabpanel")).toHaveTextContent("Hover a part");
    });

    it("can make the whole screen a tab group", () => {
      renderScreen({
        tabs: "default",
        children: [tab("a", "A"), tab("b", "B"), panel("b", "Panel B")],
      });

      fireEvent.click(screen.getByRole("tab", { name: "B" }));
      expect(screen.getByRole("tabpanel")).toHaveTextContent("Panel B");
    });
  });

  it("turns flip cards over and back", () => {
    renderScreen({
      children: [
        { type: "flip", children: [{ type: "flipInner", children: ["One"] }] },
        { type: "flip", children: [{ type: "flipInner", children: ["Two"] }] },
      ],
    });
    const [first, second] = screen.getAllByRole("button");

    fireEvent.click(first);
    expect(first).toHaveAttribute("aria-pressed", "true");
    expect(first.firstChild).toHaveClass("chapter-flip__inner--flipped");
    expect(second).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(first);
    expect(first.firstChild).not.toHaveClass("chapter-flip__inner--flipped");
  });

  it("opens the screen and tab a jump points to", () => {
    const { goToScreen } = renderScreen({
      children: [
        { type: "jump", screen: 3, text: "Third" },
        { type: "jump", screen: 4, tab: "side1", text: "Fourth" },
      ],
    });

    fireEvent.click(screen.getByRole("button", { name: "Third" }));
    expect(goToScreen).toHaveBeenLastCalledWith(2, null);
    fireEvent.click(screen.getByRole("button", { name: "Fourth" }));
    expect(goToScreen).toHaveBeenLastCalledWith(3, "side1");
  });

  it("follows Academy links in the app without reloading", () => {
    renderScreen({
      children: [
        { type: "link", href: "/academy/modules/3?chapter=4", text: "Inner" },
      ],
    });

    fireEvent.click(screen.getByRole("link", { name: "Inner" }));
    // The router took the click; a plain <a> would leave it unchanged
    expect(screen.getByTestId("location")).toHaveTextContent(
      "/academy/modules/3?chapter=4"
    );
  });

  it.each([
    ["tags", { type: "box", as: "script", text: "x" }, 'tag "script"'],
    ["tab groups", { type: "tabs", as: "iframe" }, 'tag "iframe"'],
    ["svg tags", { type: "svg", as: "foreignObject" }, 'tag "foreignObject"'],
    [
      "svg attributes",
      { type: "svg", as: "path", attrs: { onLoad: "alert(1)" } },
      'attribute "onLoad"',
    ],
  ])("refuses unsupported %s", (_, node, message) => {
    jest.spyOn(console, "error").mockImplementation(() => {});
    expect(() => renderScreen({ children: [node] })).toThrow(message);
    console.error.mockRestore();
  });

  it("refuses unknown node types", () => {
    jest.spyOn(console, "error").mockImplementation(() => {});
    expect(() => renderScreen({ children: [{ type: "video" }] })).toThrow(
      'Unknown chapter node "video"'
    );
    console.error.mockRestore();
  });
});

describe("designed chapters", () => {
  const CHAPTERS = [
    [1, 4],
    [2, 2],
    [3, 5],
    [4, 1],
    [5, 5],
    [6, 3],
  ].flatMap(([moduleNumber, count]) =>
    Array.from({ length: count }, (_, index) => [moduleNumber, index + 1])
  );

  it("has content for all 20 chapters and none beyond", () => {
    expect(CHAPTERS).toHaveLength(20);
    CHAPTERS.forEach(([m, c]) => expect(hasChapterContent(m, c)).toBe(true));
    expect(hasChapterContent(6, 4)).toBe(false);
  });

  it.each(CHAPTERS)(
    "renders every screen of module %i chapter %i",
    async (moduleNumber, chapterNumber) => {
      const chapter = await loadChapterContent(moduleNumber, chapterNumber);
      expect(chapter.screens.length).toBeGreaterThan(0);
      chapter.screens.forEach((content) => {
        const { unmount } = render(
          <MemoryRouter>
            <ChapterScreen screen={content} />
          </MemoryRouter>
        );
        expect(
          screen.getByRole("region", { name: content.label })
        ).toBeInTheDocument();
        unmount();
      });
    }
  );
});
