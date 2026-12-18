import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Button,
  ConfigProvider,
  Result,
  Skeleton,
  Tooltip,
  message,
} from "antd";
import { DownloadOutlined } from "@ant-design/icons";
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import AcademyChatbot from "./components/AcademyChatbot";
import academyService, { isRequestCancelled } from "./services/academy";
import {
  ACADEMY_THEME,
  CHAPTER_API_STATUS,
  PROGRESS_STATUS,
  sanitizeHtml,
} from "./utils";
import { hasChapterContent, loadChapterContent } from "./chapters";
import ChapterScreen from "./chapters/ChapterScreen";
import { ChapterNavigation } from "./chapters/ChapterNavigation";
import { routePath } from "../../components/route";
import { useWindowDimensions } from "../../hooks";
import "./ModuleLearningPage.scss";

// Claude Design lays chapters out on a 1440 x 800 stage scaled to the
// window. The global 80px header stays unscaled, so the stage here is the
// remaining 1440 x 720, scaled by the same rule. Narrow windows get a fluid
// layout instead, since the stage would shrink past reading size.
const STAGE_WIDTH = 1440;
const STAGE_HEIGHT = 720;
const HEADER_HEIGHT = 80;
const FLUID_BELOW_WIDTH = 1024;

export const getStageScale = (width, height) =>
  Math.min(width / STAGE_WIDTH, (height - HEADER_HEIGHT) / STAGE_HEIGHT);

const HomeIcon = () => (
  <svg
    width="20"
    height="20"
    viewBox="0 0 20 20"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.6"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    <path d="M3 9 10 3l7 6v8H3z" />
    <path d="M7 14h6" />
  </svg>
);

// Module learning page (Claude Design chapter pages), the Academy's chapter
// reader. `?chapter=<id>` opens a chapter. Designed chapters (./chapters)
// show one screen at a time; others show the chapter's text from the API.
const ModuleLearningPage = () => {
  const { moduleId } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const [module, setModule] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [saving, setSaving] = useState(false);
  // Content of the current chapter (GET /chapters/{id})
  const [content, setContent] = useState({ chapterId: null, html: null });
  const [contentError, setContentError] = useState(null);
  const [contentReloadKey, setContentReloadKey] = useState(0);
  // Screen shown within the current chapter (and the tab a screen jump
  // asked for); any other chapter opens on its first screen. `visit` counts
  // moves so a jump to the screen already shown still reopens it.
  const [screenPosition, setScreenPosition] = useState({
    chapterId: null,
    index: 0,
    tab: null,
    visit: 0,
  });
  const { windowInnerWidth, windowInnerHeight } = useWindowDimensions();
  const isFluid = windowInnerWidth < FLUID_BELOW_WIDTH;
  const stageScale = getStageScale(windowInnerWidth, windowInnerHeight);
  // Sanitised once per chapter, not on every footer/saving re-render
  const contentHtml = useMemo(
    () => (content.html ? sanitizeHtml(content.html) : ""),
    [content.html]
  );
  // Designed screens of the current chapter, loaded with the chapter
  const [designed, setDesigned] = useState({ chapterId: null, data: null });
  // Latest known status per chapter, updated by this page's own saves. The
  // progress API always writes the status it is sent, so recording a view
  // must send the current one or it would undo a completion.
  const chapterStatuses = useRef(new Map());
  // In-flight view record per chapter; completing waits on it so the two
  // writes for one chapter cannot reach the server out of order
  const viewRequests = useRef(new Map());
  // Set on unmount so a save that finishes after the learner left does not
  // navigate them back or toast on another page
  const hasLeft = useRef(false);

  const chapters = module?.chapters || [];
  const chapterParam = searchParams.get("chapter");
  // `?chapter=` supports database id, curriculum chapter_number, or 1-based index
  const requestedIndex = chapters.findIndex(
    ({ id, chapter_number }, idx) =>
      String(id) === chapterParam ||
      String(chapter_number) === chapterParam ||
      String(idx + 1) === chapterParam
  );
  const stepIndex = Math.max(requestedIndex, 0);
  const chapter = chapters[stepIndex];
  const chapterId = chapter?.id;
  const isDesigned = Boolean(
    chapter && hasChapterContent(module.order_index, chapter.chapter_number)
  );
  const moduleNumber = module?.order_index;
  const chapterNumber = chapter?.chapter_number;

  useEffect(() => {
    // Reset too: StrictMode remounts once in development
    hasLeft.current = false;
    return () => {
      hasLeft.current = true;
    };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    academyService
      .getModules({ signal: controller.signal })
      .then(({ modules = [] } = {}) => {
        const found = modules.find(({ id }) => String(id) === moduleId);
        chapterStatuses.current = new Map(
          (found?.chapters || []).map(({ id, status }) => [id, status])
        );
        setModule(found || null);
        setLoading(false);
      })
      .catch((err) => {
        if (isRequestCancelled(err)) {
          return;
        }
        setError(err.message);
        setLoading(false);
      });
    return () => controller.abort();
  }, [moduleId, reloadKey]);

  useEffect(() => {
    if (!chapterId || !isDesigned) {
      return;
    }
    let current = true;
    setContentError(null);
    loadChapterContent(moduleNumber, chapterNumber)
      .then((data) => current && setDesigned({ chapterId, data }))
      .catch((err) => current && setContentError(err.message));
    return () => {
      current = false;
    };
  }, [chapterId, isDesigned, moduleNumber, chapterNumber, contentReloadKey]);

  useEffect(() => {
    // Designed chapters ship with the app; no content to fetch
    if (!chapterId || isDesigned) {
      return;
    }
    // Moving to another step aborts the previous chapter's request
    const controller = new AbortController();
    setContentError(null);
    academyService
      .getChapter(chapterId, { signal: controller.signal })
      .then(({ content_html: html }) => setContent({ chapterId, html }))
      .catch((err) => {
        if (isRequestCancelled(err)) {
          return;
        }
        setContentError(err.message);
      });
    return () => controller.abort();
  }, [chapterId, isDesigned, contentReloadKey]);

  // Record every chapter step the learner views (Recently opened / history)
  useEffect(() => {
    if (!chapterId) {
      return;
    }
    const completed =
      chapterStatuses.current.get(chapterId) === PROGRESS_STATUS.completed;
    const request = academyService
      .updateChapterProgress(
        chapterId,
        completed
          ? CHAPTER_API_STATUS.completed
          : CHAPTER_API_STATUS.inProgress,
        { markOpened: true }
      )
      .then(({ status }) => chapterStatuses.current.set(chapterId, status))
      // Best effort: a missed view must not block learning; server and
      // network errors are already toasted by academyClient
      .catch(() => {});
    viewRequests.current.set(chapterId, request);
  }, [chapterId]);

  const backToOverview = () => navigate(routePath.academy.overview);

  const renderFrame = (content, footer = null) => (
    <ConfigProvider theme={ACADEMY_THEME}>
      <div
        className={`academy-learning${
          isFluid ? " academy-learning--fluid" : ""
        }`}
        data-testid="academy-module-learning"
      >
        <div
          className="academy-learning-frame"
          data-testid="academy-learning-frame"
          style={
            isFluid
              ? null
              : { transform: `translate(-50%, -50%) scale(${stageScale})` }
          }
        >
          {content}
          {footer}
        </div>
        <AcademyChatbot modules={module ? [module] : null} />
      </div>
    </ConfigProvider>
  );

  if (loading) {
    return renderFrame(
      <div className="academy-learning-stage">
        <div
          className="academy-learning-card"
          data-testid="academy-module-learning-loading"
        >
          <Skeleton active paragraph={{ rows: 6 }} />
        </div>
      </div>
    );
  }

  if (error || !module) {
    return renderFrame(
      <div className="academy-learning-stage">
        <div className="academy-learning-card">
          <Result
            status={error ? "error" : "404"}
            title={error ? "We couldn't load this module" : "Module not found"}
            subTitle={error}
            extra={[
              error && (
                <Button
                  key="retry"
                  type="primary"
                  onClick={() => setReloadKey((key) => key + 1)}
                >
                  Try again
                </Button>
              ),
              <Button key="back" onClick={backToOverview}>
                Back to the overview
              </Button>,
            ]}
          />
        </div>
      </div>
    );
  }

  const isFirstStep = stepIndex === 0;
  const isLastStep = stepIndex >= chapters.length - 1;
  const moduleLabel = `Module ${module.order_index}: ${module.title}`;

  // Designed screens only count once this chapter's content is in
  const designedData =
    isDesigned && designed.chapterId === chapterId ? designed.data : null;
  const chapterScreens = designedData
    ? designedData.screens.map(({ label, frame }) => ({
        label,
        framed: frame !== false,
      }))
    : [];
  const screenCount = Math.max(chapterScreens.length, 1);
  const screenIndex = Math.max(
    0,
    Math.min(
      screenPosition.chapterId === chapterId ? screenPosition.index : 0,
      screenCount - 1
    )
  );
  const isFirstScreen = screenIndex === 0;
  const isLastScreen = screenIndex === screenCount - 1;
  const isEnd = isLastStep && isLastScreen;

  const goToScreen = (index, tab = null) =>
    setScreenPosition(({ visit }) => ({
      chapterId,
      index,
      tab,
      visit: visit + 1,
    }));
  const goToStep = (index) => setSearchParams({ chapter: chapters[index].id });
  const advance = () =>
    isLastStep ? backToOverview() : goToStep(stepIndex + 1);

  // "Next step" completes the chapter; "Skip" moves on without completing.
  // Navigation waits for the save so the overview never loads stale KPIs,
  // and the footer is locked meanwhile so clicks cannot double-submit.
  const handleNextStep = () => {
    setSaving(true);
    Promise.resolve(viewRequests.current.get(chapter.id))
      .then(() =>
        academyService.updateChapterProgress(
          chapter.id,
          CHAPTER_API_STATUS.completed
        )
      )
      .then(() => {
        chapterStatuses.current.set(chapter.id, PROGRESS_STATUS.completed);
        setSaving(false);
        if (!hasLeft.current) {
          advance();
        }
      })
      .catch((err) => {
        setSaving(false);
        // Server and network errors are already toasted by academyClient
        if (!hasLeft.current && err?.status && err.status < 500) {
          message.error(err.message);
        }
      });
  };

  // "Next step" moves through the chapter's screens; on its last screen it
  // completes the chapter. "Skip" jumps to the last screen, and from there
  // moves on without completing.
  const handleNext = () =>
    isLastScreen ? handleNextStep() : goToScreen(screenIndex + 1);
  const handleSkip = () =>
    isLastScreen ? advance() : goToScreen(screenCount - 1);
  const handlePrevious = () =>
    isFirstScreen ? goToStep(stepIndex - 1) : goToScreen(screenIndex - 1);

  const renderContent = () => {
    if (designedData) {
      return (
        <ChapterNavigation.Provider
          value={{
            goToScreen,
            initialTab:
              screenPosition.chapterId === chapterId
                ? screenPosition.tab
                : null,
          }}
        >
          <ChapterScreen
            key={`${chapter.id}-${screenIndex}-${screenPosition.visit}`}
            screen={designedData.screens[screenIndex]}
          />
        </ChapterNavigation.Provider>
      );
    }
    if (contentError) {
      return (
        <div className="academy-learning-content-error">
          <p>{contentError}</p>
          <Button onClick={() => setContentReloadKey((key) => key + 1)}>
            Try again
          </Button>
        </div>
      );
    }
    if (isDesigned || content.chapterId !== chapter.id) {
      return (
        <div data-testid="academy-chapter-content-loading">
          <Skeleton active paragraph={{ rows: 6 }} title={false} />
        </div>
      );
    }
    if (!content.html) {
      return (
        <p className="academy-learning-placeholder">
          The content for this chapter is being prepared and will appear here
          soon.
        </p>
      );
    }
    return (
      <div
        className="academy-learning-content"
        data-testid="academy-chapter-content"
        // Sanitised: chapter content is authored HTML from the API
        dangerouslySetInnerHTML={{ __html: contentHtml }}
      />
    );
  };

  const breadcrumb = [
    {
      key: "home",
      node: (
        <Link to={routePath.academy.overview} aria-label="My overview">
          <HomeIcon />
        </Link>
      ),
    },
    {
      key: "courses",
      node: <Link to={routePath.academy.courses}>Course overview</Link>,
    },
    { key: "module", node: <span>{moduleLabel}</span> },
    chapter && {
      key: "chapter",
      node: (
        <span className="academy-learning-crumb-current" aria-current="page">
          {`Chapter ${chapter.chapter_number}: ${chapter.title}`}
        </span>
      ),
    },
  ].filter(Boolean);

  const topbar = (
    <div className="academy-learning-topbar">
      <nav aria-label="Breadcrumb">
        <ol className="academy-learning-breadcrumb">
          {breadcrumb.map(({ key, node }, index) => (
            <li key={key}>
              {index > 0 && (
                <span
                  className="academy-learning-crumb-separator"
                  aria-hidden="true"
                >
                  ›
                </span>
              )}
              {node}
            </li>
          ))}
        </ol>
      </nav>
      {/* Chapter downloads arrive with the content */}
      <Button
        className="academy-learning-download"
        icon={<DownloadOutlined />}
        aria-label="Download chapter"
        disabled
      />
    </div>
  );

  if (!chapter) {
    return renderFrame(
      <>
        {topbar}
        <div className="academy-learning-stage">
          <div className="academy-learning-card">
            <Result
              status="info"
              title="This module has no chapters yet"
              extra={
                <Button type="primary" onClick={backToOverview}>
                  Back to the overview
                </Button>
              }
            />
          </div>
        </div>
      </>
    );
  }

  // Designed screens carry their own heading; the chapter title stays the
  // page's h1 for assistive tech
  const hasScreens = chapterScreens.length > 0;
  const screenLabel = (index) => chapterScreens[index]?.label || chapter.title;

  return renderFrame(
    <>
      {topbar}
      <div className="academy-learning-stage">
        <article
          className={`academy-learning-card${
            hasScreens ? " academy-learning-card--screen" : ""
          }${
            hasScreens && !chapterScreens[screenIndex].framed
              ? " academy-learning-card--bare"
              : ""
          }`}
          aria-labelledby="academy-learning-title"
        >
          {!hasScreens && (
            <span className="academy-learning-eyebrow">
              Chapter {chapter.chapter_number}
            </span>
          )}
          <h1
            id="academy-learning-title"
            className={
              hasScreens ? "academy-learning-sr-only" : "academy-learning-title"
            }
          >
            {chapter.title}
          </h1>
          {renderContent()}
        </article>
      </div>
    </>,
    <footer className="academy-learning-footer">
      <div className="academy-learning-footer-start">
        <Button
          className="academy-learning-previous"
          disabled={saving || (isFirstStep && isFirstScreen)}
          onClick={handlePrevious}
        >
          Previous
        </Button>
      </div>
      <ol className="academy-learning-steps" aria-label="Screens">
        {Array.from({ length: screenCount }, (_, index) => (
          <li key={index}>
            <Tooltip
              title={`Slide ${index + 1} · ${screenLabel(index)}`}
              overlayClassName="academy-learning-step-tooltip"
            >
              <button
                type="button"
                disabled={saving}
                className={`academy-learning-step${
                  index <= screenIndex ? " academy-learning-step--reached" : ""
                }`}
                aria-label={`Screen ${
                  index + 1
                } of ${screenCount}: ${screenLabel(index)}`}
                aria-current={index === screenIndex ? "step" : null}
                onClick={() => goToScreen(index)}
              />
            </Tooltip>
          </li>
        ))}
      </ol>
      <div className="academy-learning-footer-end">
        {!isEnd && (
          <Button
            type="text"
            className="academy-learning-skip"
            disabled={saving}
            onClick={handleSkip}
          >
            Skip
          </Button>
        )}
        <Button
          type="primary"
          className="academy-learning-next"
          loading={saving}
          onClick={handleNext}
        >
          {isEnd ? "Complete" : "Next step"}
        </Button>
      </div>
    </footer>
  );
};

export default ModuleLearningPage;
