// Token props of chapter nodes -> classes from ChapterScreen.scss
const key = (value) => String(value).replace(".", "_");

const TOKEN_CLASSES = [
  ["color", (v) => `ct-color-${v}`],
  ["surface", (v) => `ct-bg-${v}`],
  ["border", (v) => `ct-b-${v}`],
  ["borderTop", (v) => `ct-bt-${v}`],
  ["borderBottom", (v) => `ct-bb-${v}`],
  ["radius", (v) => `ct-r-${key(v)}`],
  ["size", (v) => `ct-fs-${key(v)}`],
  ["weight", (v) => `ct-fw-${v}`],
  ["line", (v) => `ct-lh-${key(v)}`],
  ["tracking", (v) => `ct-ls-${v}`],
  ["align", (v) => `ct-ta-${v}`],
];

export const tokenClasses = (node, ...extra) =>
  [
    ...extra,
    ...TOKEN_CLASSES.filter(([prop]) => prop in node).map(([prop, toClass]) =>
      toClass(node[prop])
    ),
  ]
    .filter(Boolean)
    .join(" ") || null;
