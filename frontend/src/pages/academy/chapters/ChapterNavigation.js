import { createContext, useContext } from "react";

// Lets blocks inside a screen open another screen of the chapter (a 0-based
// index), optionally with one of its tabs selected; `initialTab` is the tab
// the current screen was opened with
export const ChapterNavigation = createContext({
  goToScreen: () => {},
  initialTab: null,
});

export const useChapterNavigation = () => useContext(ChapterNavigation);
