import DOMPurify from "dompurify";
import { routePath } from "../../../components/route/paths";

// Figma --color-primary-brand-100 (mirrors $academy-primary in SCSS)
export const ACADEMY_PRIMARY_COLOR = "#005EA3";

// Tooltips are portalled outside the shell; this class (AcademyLayout.scss)
// keeps them on brand against the global green tooltip rule
export const ACADEMY_TOOLTIP_CLASS = "academy-tooltip";

// Academy brand colour and Inter font for antd, mirrored from the SCSS tokens
// so antd components and portals match. Shared by every Academy page frame.
export const ACADEMY_THEME = {
  token: {
    colorPrimary: ACADEMY_PRIMARY_COLOR,
    // Tooltip background
    colorBgSpotlight: ACADEMY_PRIMARY_COLOR,
    fontFamily:
      '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
  },
};

// "Kole Johnson" -> "KJ"; prefers the learner profile name over fullname
export const getUserInitials = ({ fullname, user_profile } = {}) => {
  const profileNames = [user_profile?.first_name, user_profile?.last_name]
    .map((name) => name?.trim())
    .filter(Boolean);
  const parts = profileNames.length
    ? profileNames
    : (fullname || "").trim().split(/\s+/).filter(Boolean);
  if (!parts.length) {
    return "";
  }
  const first = parts[0][0];
  const last = parts.length > 1 ? parts[parts.length - 1][0] : "";
  return `${first}${last}`.toUpperCase();
};

// Time-of-day greeting for the learner's local clock
export const getGreeting = (date = new Date()) => {
  const hour = date.getHours();
  if (hour < 12) {
    return "Good morning";
  }
  if (hour < 18) {
    return "Good afternoon";
  }
  return "Good evening";
};

// "Wayan Galih" -> "Wayan"
export const getFirstName = (name = "") => name.trim().split(/\s+/)[0] || "";

// Display statuses as returned by the academy API
export const PROGRESS_STATUS = {
  completed: "Completed",
  inProgress: "In progress",
  notStarted: "Not started",
};

// Statuses accepted by POST /academy/chapters/{id}/progress
export const CHAPTER_API_STATUS = {
  completed: "completed",
  inProgress: "in_progress",
};

// The chapter reader lives on Course Overview (FE-04/05); keep its URL
// shape in one place so links survive if the reader moves to a nested route
export const getChapterPath = (chapterId) =>
  `${routePath.academy.courses}?chapter=${encodeURIComponent(chapterId)}`;

// Module learning page; `chapterId` opens a specific chapter step
export const getModulePath = (moduleId, chapterId) => {
  const path = `${routePath.academy.modules}/${encodeURIComponent(moduleId)}`;
  return chapterId ? `${path}?chapter=${encodeURIComponent(chapterId)}` : path;
};

// Academy HTML (course summary, chapter content) comes from the API as
// authored markup; strip scripts, handlers and other unsafe markup before
// rendering it
// Links that open a new tab (chapter sources) keep `target` but cannot reach
// back into the app
DOMPurify.addHook("afterSanitizeAttributes", (node) => {
  if (node.tagName === "A" && node.getAttribute("target") === "_blank") {
    node.setAttribute("rel", "noopener noreferrer");
  }
});

export const sanitizeHtml = (html) =>
  DOMPurify.sanitize(html || "", { ADD_ATTR: ["target"] });

// A chapter's screens (the learning page shows one at a time): its top-level
// `<section data-screen-label="...">` elements. Content without them is a
// single screen, so this returns [] and the page renders the whole HTML.
// A screen with `data-screen-frame="none"` draws its own cards, so the page
// leaves out the white card around it.
export const splitChapterScreens = (html) => {
  const template = document.createElement("template");
  template.innerHTML = html || "";
  return Array.from(template.content.children)
    .filter((element) => element.matches("section[data-screen-label]"))
    .map((element) => ({
      label: element.dataset.screenLabel,
      framed: element.dataset.screenFrame !== "none",
      html: element.outerHTML,
    }));
};
