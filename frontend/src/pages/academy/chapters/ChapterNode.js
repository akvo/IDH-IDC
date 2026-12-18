import React, { createElement } from "react";
import { Link } from "react-router-dom";
import { tokenClasses } from "./tokens";
import { Flip, FlipInner, Jump, Panel, Tab, TabsGroup } from "./widgets";

// Links in chapter content go to the Academy, outside sources or email
const SAFE_HREF = /^(https?:\/\/|\/|mailto:)/;
const SAFE_SRC = /^(https?:\/\/|\/)/;

// Only these tags and SVG attributes may come from chapter data, so the data
// cannot create scripts, frames or event handlers
const HTML_TAGS = new Set([
  "b",
  "br",
  "div",
  "em",
  "h2",
  "h3",
  "li",
  "ol",
  "p",
  "span",
  "strong",
  "sub",
  "table",
  "tbody",
  "td",
  "th",
  "thead",
  "tr",
  "ul",
]);
const SVG_TAGS = new Set(["svg", "path"]);
const SVG_ATTRS = new Set([
  "aria-hidden",
  "d",
  "fill",
  "height",
  "stroke",
  "strokeLinecap",
  "strokeLinejoin",
  "strokeWidth",
  "viewBox",
  "width",
]);

const allowed = (tags, tag) => {
  if (!tags.has(tag)) {
    throw new Error(`Unsupported chapter tag "${tag}"`);
  }
  return tag;
};

const svgAttrs = (attrs = {}) => {
  const unknown = Object.keys(attrs).find((name) => !SVG_ATTRS.has(name));
  if (unknown) {
    throw new Error(`Unsupported chapter SVG attribute "${unknown}"`);
  }
  return attrs;
};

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
      return createElement(
        allowed(HTML_TAGS, node.as || "div"),
        common,
        renderChildren(node)
      );
    case "svg":
      return createElement(
        allowed(SVG_TAGS, node.as),
        { key, ...svgAttrs(node.attrs) },
        node.children?.map((child, index) => renderNode(child, index))
      );
    case "image":
      return SAFE_SRC.test(node.src) ? (
        <img {...common} src={node.src} alt={node.alt} />
      ) : null;
    case "link":
      if (!SAFE_HREF.test(node.href)) {
        return <span {...common}>{renderChildren(node)}</span>;
      }
      if (node.external) {
        return (
          <a
            {...common}
            href={node.href}
            target="_blank"
            rel="noopener noreferrer"
          >
            {renderChildren(node)}
          </a>
        );
      }
      // Academy pages open in the app, keeping the chatbot's state
      return node.href.startsWith("/") ? (
        <Link {...common} to={node.href}>
          {renderChildren(node)}
        </Link>
      ) : (
        <a {...common} href={node.href}>
          {renderChildren(node)}
        </a>
      );
    case "tabs":
      return (
        <TabsGroup key={key} variant={node.variant} nodes={node.children}>
          {createElement(
            allowed(HTML_TAGS, node.as || "div"),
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
          as={node.as && allowed(HTML_TAGS, node.as)}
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
