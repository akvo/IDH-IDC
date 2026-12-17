import React, { createElement } from "react";
import { tokenClasses } from "./tokens";
import { Flip, FlipInner, Jump, Panel, Tab, TabsGroup } from "./widgets";

// Links in chapter content go to the Academy or to outside sources
const SAFE_HREF = /^(https?:\/\/|\/)/;

const renderChildren = (node) =>
  node.text ?? node.children?.map((child, index) => renderNode(child, index));

// eslint-disable-next-line no-unused-vars
const withoutKey = ({ key, ...props }) => props;

// Renders one node of chapter data (see ./index.js)
export const renderNode = (node, key) => {
  if (typeof node === "string") {
    return node;
  }
  const className = tokenClasses(node, node.tabNumber && "chapter-tab__number");
  const common = {
    key,
    className,
    style: node.layout,
    role: node.role,
    title: node.title,
    scope: node.scope,
    colSpan: node.colSpan,
    "aria-hidden": node.ariaHidden,
  };
  switch (node.type) {
    case "box":
      return createElement(node.as || "div", common, renderChildren(node));
    case "svg":
      return createElement(
        node.as,
        { key, ...node.attrs },
        node.children?.map((child, index) => renderNode(child, index))
      );
    case "image":
      return <img {...common} src={node.src} alt={node.alt} />;
    case "link":
      if (!SAFE_HREF.test(node.href)) {
        return <span {...common}>{renderChildren(node)}</span>;
      }
      return node.external ? (
        <a
          {...common}
          href={node.href}
          target="_blank"
          rel="noopener noreferrer"
        >
          {renderChildren(node)}
        </a>
      ) : (
        <a {...common} href={node.href}>
          {renderChildren(node)}
        </a>
      );
    case "tabs":
      return (
        <TabsGroup key={key} variant={node.variant} nodes={node.children}>
          {createElement(
            node.as || "div",
            {
              ...withoutKey(common),
              className: tokenClasses(
                node,
                "chapter-tabs",
                `chapter-tabs--${node.variant}`
              ),
            },
            renderChildren(node)
          )}
        </TabsGroup>
      );
    case "tab":
      return (
        <Tab
          key={key}
          tabKey={node.key}
          className={className}
          style={node.layout}
        >
          {renderChildren(node)}
        </Tab>
      );
    case "panel":
      return (
        <Panel
          key={key}
          tabKey={node.key}
          as={node.as}
          className={className}
          style={node.layout}
        >
          {renderChildren(node)}
        </Panel>
      );
    case "flip":
      return (
        <Flip key={key} className={className} style={node.layout}>
          {renderChildren(node)}
        </Flip>
      );
    case "flipInner":
      return (
        <FlipInner key={key} className={className} style={node.layout}>
          {renderChildren(node)}
        </FlipInner>
      );
    case "jump":
      return (
        <Jump
          key={key}
          screen={node.screen}
          tab={node.tab}
          className={className}
          style={node.layout}
        >
          {renderChildren(node)}
        </Jump>
      );
    default:
      throw new Error(`Unknown chapter node "${node.type}"`);
  }
};
