import { sanitizeHtml, splitChapterScreens } from "..";

describe("splitChapterScreens", () => {
  it("returns each top-level labelled section as a screen", () => {
    const screens = splitChapterScreens(
      '<section data-screen-label="In this chapter" style="padding:20px"><h2>One</h2></section>' +
        '<section data-screen-label="Essentials"><p>Two</p></section>'
    );

    expect(screens.map(({ label }) => label)).toEqual([
      "In this chapter",
      "Essentials",
    ]);
    expect(screens.map(({ framed }) => framed)).toEqual([true, true]);
    // The whole section is kept, so its own layout styles still apply
    expect(screens[0].html).toBe(
      '<section data-screen-label="In this chapter" style="padding:20px"><h2>One</h2></section>'
    );
  });

  it("marks screens that draw their own cards as unframed", () => {
    const [screen] = splitChapterScreens(
      '<section data-screen-label="Story" data-screen-frame="none"><div>Card</div></section>'
    );

    expect(screen.framed).toBe(false);
  });

  it("keeps new-tab links and makes them safe", () => {
    const html = sanitizeHtml(
      '<a href="https://example.org" target="_blank">Source</a><a href="/x">Local</a>'
    );

    expect(html).toContain('target="_blank"');
    expect(html).toContain('rel="noopener noreferrer"');
    expect(html).toContain('<a href="/x">Local</a>');
  });

  it("treats content without labelled sections as one screen", () => {
    expect(splitChapterScreens("<h2>Title</h2><p>Body</p>")).toEqual([]);
    expect(splitChapterScreens("<section><p>No label</p></section>")).toEqual(
      []
    );
  });

  it("ignores labelled sections nested inside other markup", () => {
    expect(
      splitChapterScreens(
        '<div><section data-screen-label="Nested"><p>x</p></section></div>'
      )
    ).toEqual([]);
  });

  it("handles empty content", () => {
    expect(splitChapterScreens(null)).toEqual([]);
    expect(splitChapterScreens("")).toEqual([]);
  });

  it("keeps screen labels through sanitising", () => {
    const html = sanitizeHtml(
      '<section data-screen-label="Safe" onclick="alert(1)"><p>x</p></section>'
    );

    const [screen] = splitChapterScreens(html);
    expect(screen.label).toBe("Safe");
    expect(screen.html).not.toContain("onclick");
  });
});
