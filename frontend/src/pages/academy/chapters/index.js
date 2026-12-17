// Designed chapter content (Claude Design chapter pages), one JSON file per
// chapter, loaded when the chapter opens. A chapter is
// { screens: [{ label, frame?, tabs?, tokens?, layout?, children }] }; its
// nodes are primitives and widgets rendered by ChapterNode:
//
// - box: an element (`as`, default div) with token props and `text` or
//   `children`; image, link and svg
// - tabs (group, `variant`: default | steps | progress | hover), tab, panel
// - flip and flipInner: a card that turns over
// - jump: opens another screen (`screen` from 1, optional `tab`)
//
// Token props (color, surface, border, borderTop, borderBottom, radius, size,
// weight, line, tracking, align) map to ChapterScreen.scss classes; `layout`
// holds the screen-specific geometry (grid templates, sizes, spacing).
// The files are generated from the design; see docs in the PR.
const LOADERS = {
  "1-1": () => import("./content/module-1/chapter-1.json"),
  "1-2": () => import("./content/module-1/chapter-2.json"),
  "1-3": () => import("./content/module-1/chapter-3.json"),
  "1-4": () => import("./content/module-1/chapter-4.json"),
  "2-1": () => import("./content/module-2/chapter-1.json"),
  "2-2": () => import("./content/module-2/chapter-2.json"),
  "3-1": () => import("./content/module-3/chapter-1.json"),
  "3-2": () => import("./content/module-3/chapter-2.json"),
  "3-3": () => import("./content/module-3/chapter-3.json"),
  "3-4": () => import("./content/module-3/chapter-4.json"),
  "3-5": () => import("./content/module-3/chapter-5.json"),
  "4-1": () => import("./content/module-4/chapter-1.json"),
  "5-1": () => import("./content/module-5/chapter-1.json"),
  "5-2": () => import("./content/module-5/chapter-2.json"),
  "5-3": () => import("./content/module-5/chapter-3.json"),
  "5-4": () => import("./content/module-5/chapter-4.json"),
  "5-5": () => import("./content/module-5/chapter-5.json"),
  "6-1": () => import("./content/module-6/chapter-1.json"),
  "6-2": () => import("./content/module-6/chapter-2.json"),
  "6-3": () => import("./content/module-6/chapter-3.json"),
};

export const hasChapterContent = (moduleNumber, chapterNumber) =>
  Boolean(LOADERS[`${moduleNumber}-${chapterNumber}`]);

export const loadChapterContent = (moduleNumber, chapterNumber) =>
  LOADERS[`${moduleNumber}-${chapterNumber}`]().then(
    (loaded) => loaded.default || loaded
  );
