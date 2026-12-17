import React from "react";
import { renderNode } from "./ChapterNode";
import { tokenClasses } from "./tokens";
import { TabsGroup } from "./widgets";
import "./ChapterScreen.scss";

// One designed screen of a chapter: the section and its node tree
const ChapterScreen = ({ screen }) => {
  const section = (
    <section
      className={tokenClasses(
        screen.tokens || {},
        "chapter-screen",
        screen.tabs && `chapter-tabs chapter-tabs--${screen.tabs}`
      )}
      style={screen.layout}
      aria-label={screen.label}
      data-testid="chapter-screen"
    >
      {screen.children?.map((node, index) => renderNode(node, index))}
    </section>
  );
  return screen.tabs ? (
    <TabsGroup variant={screen.tabs} nodes={screen.children}>
      {section}
    </TabsGroup>
  ) : (
    section
  );
};

export default ChapterScreen;
