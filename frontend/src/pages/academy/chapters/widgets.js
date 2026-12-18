import React, { createContext, useContext, useMemo, useState } from "react";
import { useChapterNavigation } from "./ChapterNavigation";

// Interactive parts of chapter screens. Their data nodes keep the design's
// layout; these components add the behaviour and state.

const TabsContext = createContext(null);
const FlipContext = createContext(false);

// Tab keys of a group in document order, not counting nested groups
const collectTabKeys = (nodes, keys = []) => {
  (nodes || []).forEach((node) => {
    if (!node || typeof node !== "object" || node.type === "tabs") {
      return;
    }
    if (node.type === "tab") {
      keys.push(node.key);
    }
    collectTabKeys(node.children, keys);
  });
  return keys;
};

// A group of tabs and their panels. A "hover" group selects on hover and
// starts with no tab (its "" panel shows); others start on the first tab, or
// the one a screen jump asked for.
export const TabsGroup = ({ variant = "default", nodes, children }) => {
  const { initialTab } = useChapterNavigation();
  const keys = useMemo(() => collectTabKeys(nodes), [nodes]);
  const hover = variant === "hover";
  const [selected, setSelected] = useState(() => {
    if (keys.includes(initialTab)) {
      return initialTab;
    }
    return hover ? "" : keys[0];
  });
  const value = useMemo(
    () => ({ selected, select: setSelected, keys, hover }),
    [selected, keys, hover]
  );
  return <TabsContext.Provider value={value}>{children}</TabsContext.Provider>;
};

export const Tab = ({ tabKey, className, style, children }) => {
  const { selected, select, keys, hover } = useContext(TabsContext);
  const past = keys.indexOf(tabKey) < keys.indexOf(selected);
  const leave = (event) => {
    // Moving onto another tab keeps a part selected
    if (!event.relatedTarget?.closest?.('[role="tab"]')) {
      select("");
    }
  };
  return (
    <button
      type="button"
      role="tab"
      aria-selected={selected === tabKey}
      className={[className, "chapter-tab", past && "chapter-tab--past"]
        .filter(Boolean)
        .join(" ")}
      style={style}
      onClick={() => select(tabKey)}
      {...(hover && {
        onMouseEnter: () => select(tabKey),
        onMouseLeave: leave,
      })}
    >
      {children}
    </button>
  );
};

export const Panel = ({
  tabKey,
  as: Tag = "div",
  className,
  style,
  children,
}) => {
  const { selected } = useContext(TabsContext);
  if (selected !== tabKey) {
    return null;
  }
  return (
    <Tag role="tabpanel" className={className} style={style}>
      {children}
    </Tag>
  );
};

// A card that turns over; its FlipInner rotates
export const Flip = ({ className, style, children }) => {
  const [flipped, setFlipped] = useState(false);
  return (
    <FlipContext.Provider value={flipped}>
      <button
        type="button"
        aria-pressed={flipped}
        className={[className, "chapter-flip"].filter(Boolean).join(" ")}
        style={style}
        onClick={() => setFlipped((value) => !value)}
      >
        {children}
      </button>
    </FlipContext.Provider>
  );
};

export const FlipInner = ({ className, style, children }) => {
  const flipped = useContext(FlipContext);
  return (
    <span
      className={[
        className,
        "chapter-flip__inner",
        flipped && "chapter-flip__inner--flipped",
      ]
        .filter(Boolean)
        .join(" ")}
      style={style}
    >
      {children}
    </span>
  );
};

// Opens another screen of the chapter (counted from 1), optionally on a tab
export const Jump = ({ screen, tab, className, style, children }) => {
  const { goToScreen } = useChapterNavigation();
  return (
    <button
      type="button"
      className={[className, "chapter-jump"].filter(Boolean).join(" ")}
      style={style}
      onClick={() => goToScreen(screen - 1, tab || null)}
    >
      {children}
    </button>
  );
};
