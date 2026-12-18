import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route, useLocation } from "react-router-dom";
import { message } from "antd";
import ModuleLearningPage, { getStageScale } from "../ModuleLearningPage";
import academyService from "../services/academy";
import { hasChapterContent, loadChapterContent } from "../chapters";

// Chapters render their API HTML unless a test provides designed content
jest.mock("../chapters", () => ({
  hasChapterContent: jest.fn(() => false),
  loadChapterContent: jest.fn(),
}));

jest.mock("../services/academy", () => ({
  __esModule: true,
  isRequestCancelled: (error) => Boolean(error?.__CANCEL__),
  default: {
    getModules: jest.fn(),
    getChapter: jest.fn(),
    updateChapterProgress: jest.fn(),
  },
}));

const chapterTitles = [
  "Why living income matters",
  "Defining the benchmark",
  "Measuring actual income",
];

const buildModules = ({ chapters = chapterTitles, statuses = {} } = {}) => ({
  total_modules: 2,
  course_summary_html: "<p>Course summary</p>",
  modules: [
    {
      id: 11,
      order_index: 1,
      title: "The concept of living income",
      description: "Understand what a living income means.",
      estimated_minutes: 30,
      icon_theme: "blue",
      progress_pct: 0,
      status: "Not started",
      tags: [{ id: 1, name: "Living income", slug: "living-income" }],
      chapters: chapters.map((title, index) => ({
        id: 101 + index,
        chapter_number: index + 1,
        title,
        estimated_minutes: 5,
        status: statuses[101 + index] || "Not started",
        tags: [],
      })),
    },
    {
      id: 12,
      order_index: 2,
      title: "Second module",
      description: "Second module description.",
      estimated_minutes: 20,
      icon_theme: "green",
      progress_pct: 0,
      status: "Not started",
      tags: [],
      chapters: [],
    },
  ],
});

const LocationDisplay = () => {
  const location = useLocation();
  return (
    <div data-testid="location">{`${location.pathname}${location.search}`}</div>
  );
};

const renderPage = (path = "/academy/modules/11") =>
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route
          path="/academy/modules/:moduleId"
          element={
            <>
              <ModuleLearningPage />
              <LocationDisplay />
            </>
          }
        />
        <Route path="*" element={<LocationDisplay />} />
      </Routes>
    </MemoryRouter>
  );

const location = () => screen.getByTestId("location");

const deferred = () => {
  let resolve;
  let reject;
  const promise = new Promise((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
};

const saveResponse = (id, status) => ({
  chapter_id: id,
  status: status === "completed" ? "Completed" : "In progress",
  last_opened_at: "2026-11-10T10:00:00Z",
  completed_at: status === "completed" ? "2026-11-10T10:05:00Z" : null,
  module_id: 11,
  module_progress_pct: status === "completed" ? 33 : 0,
  module_status: "In progress",
  course_progress_pct: status === "completed" ? 10 : 0,
  modules_completed: 0,
  chapters_completed: status === "completed" ? 1 : 0,
});

// Completion saves carry no options; view records pass { markOpened: true }
const completionCalls = () =>
  academyService.updateChapterProgress.mock.calls.filter(
    (call) => call.length === 2
  );
const viewCall = (id, status) => [id, status, { markOpened: true }];
const title = () => screen.getByRole("heading", { level: 1 });

describe("ModuleLearningPage", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    academyService.getModules.mockResolvedValue(buildModules());
    academyService.getChapter.mockImplementation((id) =>
      Promise.resolve({ id, content_html: `<p>Content of chapter ${id}</p>` })
    );
    academyService.updateChapterProgress.mockImplementation((id, status) =>
      Promise.resolve(saveResponse(id, status))
    );
  });

  it("shows a skeleton while the module loads", async () => {
    renderPage();
    expect(
      screen.getByTestId("academy-module-learning-loading")
    ).toBeInTheDocument();
    expect(await screen.findByRole("heading", { level: 1 })).toBeVisible();
  });

  it("opens the first chapter with breadcrumb and its content", async () => {
    renderPage();

    expect(
      await screen.findByText("Why living income matters", {
        selector: "h1",
      })
    ).toBeInTheDocument();
    const breadcrumb = screen.getByRole("navigation", { name: "Breadcrumb" });
    expect(breadcrumb).toHaveTextContent("Course overview");
    expect(breadcrumb).toHaveTextContent(
      "Module 1: The concept of living income"
    );
    expect(breadcrumb).toHaveTextContent(
      "Chapter 1: Why living income matters"
    );
    expect(await screen.findByText("Content of chapter 101")).toBeVisible();
    // Nothing comes before the first screen of the first chapter
    expect(screen.getByRole("button", { name: "Previous" })).toBeDisabled();
    expect(
      screen.getByRole("button", {
        name: "Screen 1 of 1: Why living income matters",
      })
    ).toHaveAttribute("aria-current", "step");
  });

  it("opens the chapter given in the URL", async () => {
    renderPage("/academy/modules/11?chapter=102");
    await waitFor(() => expect(title()).toHaveTextContent("Defining"));
    expect(screen.getByRole("button", { name: "Previous" })).toBeVisible();
  });

  it("falls back to the first chapter for an unknown chapter id", async () => {
    renderPage("/academy/modules/11?chapter=999");
    await waitFor(() => expect(title()).toHaveTextContent("Why living"));
  });

  it("records the opened chapter as viewed", async () => {
    renderPage();
    await waitFor(() =>
      expect(academyService.updateChapterProgress).toHaveBeenCalledWith(
        ...viewCall(101, "in_progress")
      )
    );
  });

  it("keeps a completed chapter completed when recording its view", async () => {
    academyService.getModules.mockResolvedValue(
      buildModules({ statuses: { 101: "Completed" } })
    );
    renderPage();
    await waitFor(() =>
      expect(academyService.updateChapterProgress).toHaveBeenCalledWith(
        ...viewCall(101, "completed")
      )
    );
  });

  it("completes the chapter and moves on with Next step", async () => {
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: "Next step" }));

    await waitFor(() =>
      expect(location()).toHaveTextContent("/academy/modules/11?chapter=102")
    );
    expect(completionCalls()).toEqual([[101, "completed"]]);
    expect(title()).toHaveTextContent("Defining the benchmark");
    await waitFor(() =>
      expect(academyService.updateChapterProgress).toHaveBeenCalledWith(
        ...viewCall(102, "in_progress")
      )
    );
  });

  it("sends completed when revisiting a chapter completed on this page", async () => {
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: "Next step" }));
    await waitFor(() => expect(location()).toHaveTextContent("?chapter=102"));
    academyService.updateChapterProgress.mockClear();

    fireEvent.click(screen.getByRole("button", { name: "Previous" }));
    await waitFor(() =>
      expect(academyService.updateChapterProgress).toHaveBeenCalledWith(
        ...viewCall(101, "completed")
      )
    );
  });

  it("locks the footer until the save lands, then moves on", async () => {
    const save = deferred();
    renderPage();
    const next = await screen.findByRole("button", { name: "Next step" });
    academyService.updateChapterProgress.mockReturnValueOnce(save.promise);

    fireEvent.click(next);
    await waitFor(() => expect(completionCalls()).toHaveLength(1));
    expect(next).toHaveClass("ant-btn-loading");
    expect(screen.getByRole("button", { name: "Skip" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Previous" })).toBeDisabled();
    expect(
      screen.getByRole("button", { name: /Screen 1 of 1/ })
    ).toBeDisabled();
    fireEvent.click(next);
    expect(completionCalls()).toHaveLength(1);
    expect(location()).toHaveTextContent("/academy/modules/11");
    expect(location()).not.toHaveTextContent("chapter=102");

    save.resolve(saveResponse(101, "completed"));
    await waitFor(() => expect(location()).toHaveTextContent("?chapter=102"));
  });

  it("waits for the chapter's view record before completing it", async () => {
    const view = deferred();
    academyService.updateChapterProgress.mockReturnValueOnce(view.promise);
    renderPage();

    fireEvent.click(await screen.findByRole("button", { name: "Next step" }));
    await Promise.resolve();
    expect(completionCalls()).toHaveLength(0);

    view.resolve(saveResponse(101, "in_progress"));
    await waitFor(() =>
      expect(completionCalls()).toEqual([[101, "completed"]])
    );
  });

  it("still completes and advances with Next step if recording the view fails", async () => {
    const view = deferred();
    academyService.updateChapterProgress.mockReturnValueOnce(view.promise);
    renderPage();

    fireEvent.click(await screen.findByRole("button", { name: "Next step" }));
    view.reject({ status: 500, message: "Boom" });

    await waitFor(() =>
      expect(location()).toHaveTextContent("/academy/modules/11?chapter=102")
    );
    expect(completionCalls()).toEqual([[101, "completed"]]);
  });

  it("does not pull the learner back when they leave during a save", async () => {
    const save = deferred();
    renderPage();
    const next = await screen.findByRole("button", { name: "Next step" });
    await waitFor(() =>
      expect(academyService.updateChapterProgress).toHaveBeenCalledTimes(1)
    );
    academyService.updateChapterProgress.mockReturnValueOnce(save.promise);

    fireEvent.click(next);
    await waitFor(() => expect(completionCalls()).toHaveLength(1));
    fireEvent.click(screen.getByRole("link", { name: "Course overview" }));
    expect(location()).toHaveTextContent("/academy/courses");

    save.resolve(saveResponse(101, "completed"));
    await Promise.resolve();
    await Promise.resolve();
    expect(location()).toHaveTextContent("/academy/courses");
  });

  it("suppresses client error toasts when a save rejects after leaving", async () => {
    const error = jest.spyOn(message, "error").mockImplementation(() => {});
    const save = deferred();
    renderPage();
    const next = await screen.findByRole("button", { name: "Next step" });
    await waitFor(() =>
      expect(academyService.updateChapterProgress).toHaveBeenCalledTimes(1)
    );
    academyService.updateChapterProgress.mockReturnValueOnce(save.promise);

    fireEvent.click(next);
    await waitFor(() => expect(completionCalls()).toHaveLength(1));
    fireEvent.click(screen.getByRole("link", { name: "Course overview" }));
    expect(location()).toHaveTextContent("/academy/courses");

    save.reject({ status: 404, message: "Chapter not found" });
    await Promise.resolve();
    await Promise.resolve();
    expect(error).not.toHaveBeenCalled();
    error.mockRestore();
  });

  it("moves on and records the next view without completing on Skip", async () => {
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: "Skip" }));

    expect(location()).toHaveTextContent("?chapter=102");
    await waitFor(() =>
      expect(academyService.updateChapterProgress).toHaveBeenCalledWith(
        ...viewCall(102, "in_progress")
      )
    );
    expect(completionCalls()).toHaveLength(0);
  });

  it("goes back a step with Previous", async () => {
    renderPage("/academy/modules/11?chapter=102");
    fireEvent.click(await screen.findByRole("button", { name: "Previous" }));
    expect(location()).toHaveTextContent("?chapter=101");
  });

  it("completes the module on the last step", async () => {
    renderPage("/academy/modules/11?chapter=103");
    const finish = await screen.findByRole("button", {
      name: "Complete",
    });
    expect(screen.queryByRole("button", { name: "Skip" })).toBeNull();

    fireEvent.click(finish);
    // Only after the save, so the overview loads the new KPIs
    expect(location()).toHaveTextContent("/academy/modules/11");
    await waitFor(() =>
      expect(location()).toHaveTextContent("/academy/overview")
    );
    expect(completionCalls()).toEqual([[103, "completed"]]);
  });

  it("waits for the completion save before navigating on Complete", async () => {
    const save = deferred();
    renderPage("/academy/modules/11?chapter=103");
    const finish = await screen.findByRole("button", {
      name: "Complete",
    });
    await waitFor(() =>
      expect(academyService.updateChapterProgress).toHaveBeenCalledWith(
        ...viewCall(103, "in_progress")
      )
    );
    academyService.updateChapterProgress.mockReturnValueOnce(save.promise);

    fireEvent.click(finish);
    await waitFor(() => expect(completionCalls()).toHaveLength(1));
    expect(finish).toHaveClass("ant-btn-loading");
    expect(location()).toHaveTextContent("/academy/modules/11?chapter=103");

    save.resolve(saveResponse(103, "completed"));
    await waitFor(() =>
      expect(location()).toHaveTextContent("/academy/overview")
    );
  });

  it("renders a disabled Previous and Complete without Skip for a single-chapter module", async () => {
    academyService.getModules.mockResolvedValue(
      buildModules({ chapters: ["Only chapter"] })
    );
    renderPage();

    const finish = await screen.findByRole("button", {
      name: "Complete",
    });
    expect(screen.getByRole("button", { name: "Previous" })).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Skip" })).toBeNull();

    fireEvent.click(finish);
    await waitFor(() =>
      expect(location()).toHaveTextContent("/academy/overview")
    );
    expect(completionCalls()).toEqual([[101, "completed"]]);
  });

  it("shows a client error from saving progress", async () => {
    const error = jest.spyOn(message, "error").mockImplementation(() => {});
    academyService.updateChapterProgress.mockRejectedValue({
      status: 404,
      message: "Chapter not found",
    });
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: "Next step" }));

    await waitFor(() =>
      expect(error).toHaveBeenCalledWith("Chapter not found")
    );
    // Stays on the step so the learner can try again
    expect(location()).not.toHaveTextContent("chapter=102");
    expect(screen.getByRole("button", { name: "Next step" })).toBeEnabled();
    error.mockRestore();
  });

  it("leaves server errors from saving to the global toast", async () => {
    const error = jest.spyOn(message, "error").mockImplementation(() => {});
    academyService.updateChapterProgress.mockRejectedValue({
      status: 500,
      message: "Boom",
    });
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: "Next step" }));

    await waitFor(() => expect(completionCalls()).toHaveLength(1));
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Next step" })).not.toHaveClass(
        "ant-btn-loading"
      )
    );
    expect(error).not.toHaveBeenCalled();
    error.mockRestore();
  });

  it("shows not found for an unknown module", async () => {
    renderPage("/academy/modules/999");
    expect(await screen.findByText("Module not found")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  });

  it("shows an empty state for a module without chapters", async () => {
    renderPage("/academy/modules/12");
    expect(
      await screen.findByText("This module has no chapters yet")
    ).toBeInTheDocument();
    fireEvent.click(
      screen.getByRole("button", { name: "Back to the overview" })
    );
    expect(location()).toHaveTextContent("/academy/overview");
  });

  it("shows the error and retries", async () => {
    academyService.getModules
      .mockRejectedValueOnce({ status: null, message: "Network Error" })
      .mockResolvedValueOnce(buildModules());
    renderPage();

    expect(
      await screen.findByText("We couldn't load this module")
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));

    await waitFor(() => expect(title()).toHaveTextContent("Why living"));
    expect(academyService.getModules).toHaveBeenCalledTimes(2);
  });

  it("cancels the request when leaving the page", () => {
    let signal;
    academyService.getModules.mockImplementation((options) => {
      signal = options.signal;
      return new Promise((resolve, reject) =>
        signal.addEventListener("abort", () => reject({ __CANCEL__: true }))
      );
    });
    const { unmount } = renderPage();

    unmount();
    expect(signal.aborted).toBe(true);
  });

  describe("stage", () => {
    const resize = (width, height) => {
      window.innerWidth = width;
      window.innerHeight = height;
    };
    const original = { width: window.innerWidth, height: window.innerHeight };
    afterEach(() => resize(original.width, original.height));

    it.each([
      [1440, 800, 1],
      [1920, 1040, 1.3333],
      [1280, 720, 0.8889],
      [1366, 657, 0.8014],
    ])("scales the 1440 x 720 stage to a %i x %i window", (w, h, scale) => {
      expect(getStageScale(w, h)).toBeCloseTo(scale, 4);
    });

    it("scales the frame to the window", async () => {
      resize(1920, 1040);
      renderPage();
      await screen.findByRole("heading", { level: 1 });

      expect(screen.getByTestId("academy-learning-frame").style.transform).toBe(
        `translate(-50%, -50%) scale(${getStageScale(1920, 1040)})`
      );
      expect(screen.getByTestId("academy-module-learning")).not.toHaveClass(
        "academy-learning--fluid"
      );
    });

    it("lets the frame flow on narrow windows", async () => {
      resize(800, 900);
      renderPage();
      await screen.findByRole("heading", { level: 1 });

      expect(screen.getByTestId("academy-module-learning")).toHaveClass(
        "academy-learning--fluid"
      );
      expect(screen.getByTestId("academy-learning-frame").style.transform).toBe(
        ""
      );
    });
  });

  describe("designed chapters", () => {
    const text = (value) => ({ type: "box", as: "p", text: value });
    // Chapter N of module 1: three screens of text
    const chapterData = (number) => ({
      screens: ["In this chapter", "Essentials", "Key considerations"].map(
        (label, index) => ({
          label,
          children: [text(`Chapter ${number} screen ${index + 1}`)],
        })
      ),
    });
    const useDesigned = (dataFor = chapterData) => {
      hasChapterContent.mockImplementation(
        (moduleNumber) => moduleNumber === 1
      );
      loadChapterContent.mockImplementation((moduleNumber, number) =>
        Promise.resolve(dataFor(number))
      );
    };
    const content = () => screen.getByTestId("chapter-screen");

    beforeEach(() => useDesigned());

    it("shows one screen at a time without fetching the API content", async () => {
      renderPage();

      expect(await screen.findByText("Chapter 1 screen 1")).toBeVisible();
      expect(screen.queryByText("Chapter 1 screen 2")).toBeNull();
      expect(loadChapterContent).toHaveBeenCalledWith(1, 1);
      expect(academyService.getChapter).not.toHaveBeenCalled();
      expect(
        screen.getByRole("button", { name: "Screen 1 of 3: In this chapter" })
      ).toHaveAttribute("aria-current", "step");
      expect(
        screen.getByRole("button", {
          name: "Screen 3 of 3: Key considerations",
        })
      ).toBeInTheDocument();
      expect(
        screen.getByRole("region", { name: "In this chapter" })
      ).toBeVisible();
      // The chapter title stays the page heading for assistive tech
      expect(title()).toHaveTextContent("Why living income matters");
      expect(title()).toHaveClass("academy-learning-sr-only");
    });

    it("shows a skeleton until the chapter's screens load", async () => {
      const load = deferred();
      loadChapterContent.mockReturnValueOnce(load.promise);
      renderPage();

      expect(
        await screen.findByTestId("academy-chapter-content-loading")
      ).toBeInTheDocument();
      load.resolve(chapterData(1));
      expect(await screen.findByText("Chapter 1 screen 1")).toBeVisible();
    });

    it("shows a load error and retries", async () => {
      loadChapterContent.mockRejectedValueOnce(new Error("Chunk failed"));
      renderPage();

      expect(await screen.findByText("Chunk failed")).toBeInTheDocument();
      fireEvent.click(screen.getByRole("button", { name: "Try again" }));
      expect(await screen.findByText("Chapter 1 screen 1")).toBeVisible();
    });

    it("moves through the screens before completing the chapter", async () => {
      renderPage();
      await screen.findByText("Chapter 1 screen 1");

      fireEvent.click(screen.getByRole("button", { name: "Next step" }));
      expect(content()).toHaveTextContent("Chapter 1 screen 2");
      fireEvent.click(screen.getByRole("button", { name: "Next step" }));
      expect(content()).toHaveTextContent("Chapter 1 screen 3");
      expect(completionCalls()).toHaveLength(0);
      expect(location()).not.toHaveTextContent("chapter=102");

      fireEvent.click(screen.getByRole("button", { name: "Next step" }));
      await waitFor(() => expect(location()).toHaveTextContent("?chapter=102"));
      expect(completionCalls()).toEqual([[101, "completed"]]);
      // The next chapter opens on its first screen
      expect(await screen.findByText("Chapter 2 screen 1")).toBeVisible();
    });

    it("skips to the chapter's last screen, then on without completing", async () => {
      renderPage();
      await screen.findByText("Chapter 1 screen 1");

      fireEvent.click(screen.getByRole("button", { name: "Skip" }));
      expect(content()).toHaveTextContent("Chapter 1 screen 3");
      expect(location()).not.toHaveTextContent("chapter=102");

      fireEvent.click(screen.getByRole("button", { name: "Skip" }));
      expect(location()).toHaveTextContent("?chapter=102");
      expect(completionCalls()).toHaveLength(0);
    });

    it("goes back a screen, then to the previous chapter", async () => {
      renderPage("/academy/modules/11?chapter=102");
      await screen.findByText("Chapter 2 screen 1");

      fireEvent.click(screen.getByRole("button", { name: /Screen 2 of 3/ }));
      expect(content()).toHaveTextContent("Chapter 2 screen 2");
      expect(
        screen.getByRole("button", { name: /Screen 2 of 3/ })
      ).toHaveAttribute("aria-current", "step");

      fireEvent.click(screen.getByRole("button", { name: "Previous" }));
      expect(content()).toHaveTextContent("Chapter 2 screen 1");
      fireEvent.click(screen.getByRole("button", { name: "Previous" }));
      expect(location()).toHaveTextContent("?chapter=101");
    });

    it("runs tabs, flip cards and screen jumps", async () => {
      const tab = (key, label) => ({ type: "tab", key, text: label });
      const panel = (key, body) => ({ type: "panel", key, text: body });
      useDesigned(() => ({
        screens: [
          {
            label: "Intro",
            children: [
              { type: "jump", screen: 3, text: "Jump to the end" },
              { type: "jump", screen: 2, tab: "b", text: "Go to B" },
              {
                type: "tabs",
                children: [
                  tab("a", "Tab A"),
                  tab("b", "Tab B"),
                  panel("a", "Panel A"),
                  panel("b", "Panel B"),
                ],
              },
              {
                type: "flip",
                children: [{ type: "flipInner", children: ["Card"] }],
              },
            ],
          },
          {
            label: "Options",
            tabs: "default",
            children: [
              tab("a", "Option A"),
              tab("b", "Option B"),
              { type: "jump", screen: 2, tab: "b", text: "Show B here" },
              panel("a", "Panel A"),
              panel("b", "Panel B"),
            ],
          },
          { label: "End", children: [text("Screen three")] },
        ],
      }));
      renderPage();

      const tabB = await screen.findByRole("tab", { name: "Tab B" });
      expect(screen.queryByText("Panel B")).toBeNull();
      fireEvent.click(tabB);
      expect(tabB).toHaveAttribute("aria-selected", "true");
      expect(screen.getByText("Panel B")).toBeVisible();
      expect(screen.queryByText("Panel A")).toBeNull();

      const card = screen.getByRole("button", { name: "Card" });
      fireEvent.click(card);
      expect(card).toHaveAttribute("aria-pressed", "true");

      // A jump can open a screen on a given tab
      fireEvent.click(screen.getByRole("button", { name: "Go to B" }));
      expect(screen.getByRole("tab", { name: "Option B" })).toHaveAttribute(
        "aria-selected",
        "true"
      );
      // Footer navigation opens screens on their first tab
      fireEvent.click(screen.getByRole("button", { name: "Previous" }));
      fireEvent.click(screen.getByRole("button", { name: "Next step" }));
      expect(screen.getByRole("tab", { name: "Option A" })).toHaveAttribute(
        "aria-selected",
        "true"
      );
      // ...and a jump to the screen already shown still opens its tab
      fireEvent.click(screen.getByRole("button", { name: "Show B here" }));
      expect(screen.getByRole("tab", { name: "Option B" })).toHaveAttribute(
        "aria-selected",
        "true"
      );

      fireEvent.click(screen.getByRole("button", { name: "Previous" }));
      fireEvent.click(screen.getByRole("button", { name: "Jump to the end" }));
      expect(content()).toHaveTextContent("Screen three");
    });

    it("leaves out the white card for screens that draw their own", async () => {
      useDesigned(() => ({
        screens: [
          { label: "Intro", children: [text("Framed")] },
          { label: "Story", frame: false, children: [text("Own cards")] },
        ],
      }));
      renderPage();
      const card = () => screen.getByRole("article");

      await screen.findByText("Framed");
      expect(card()).not.toHaveClass("academy-learning-card--bare");
      fireEvent.click(screen.getByRole("button", { name: "Next step" }));
      expect(screen.getByText("Own cards")).toBeVisible();
      expect(card()).toHaveClass("academy-learning-card--bare");
    });

    it("completes the module on the last screen of the last chapter", async () => {
      renderPage("/academy/modules/11?chapter=103");
      await screen.findByText("Chapter 3 screen 1");

      fireEvent.click(screen.getByRole("button", { name: /Screen 3 of 3/ }));
      expect(screen.queryByRole("button", { name: "Skip" })).toBeNull();
      fireEvent.click(screen.getByRole("button", { name: "Complete" }));
      await waitFor(() =>
        expect(location()).toHaveTextContent("/academy/overview")
      );
      expect(completionCalls()).toEqual([[103, "completed"]]);
    });
  });

  describe("chapter content", () => {
    it("renders the chapter's sanitised content", async () => {
      window.__xss = false;
      academyService.getChapter.mockResolvedValue({
        id: 101,
        content_html:
          '<div class="callout-box">Key context</div><img src="x" onerror="window.__xss = true"><script>window.__xss = true</script>',
      });
      renderPage();

      expect(await screen.findByText("Key context")).toBeInTheDocument();
      expect(
        document.querySelector(".academy-learning-content script")
      ).toBeNull();
      expect(
        document.querySelector(".academy-learning-content img")
      ).not.toHaveAttribute("onerror");
      expect(window.__xss).toBe(false);
      expect(academyService.getChapter).toHaveBeenCalledWith(
        101,
        expect.objectContaining({ signal: expect.anything() })
      );
    });

    it("loads the next chapter's content when moving on", async () => {
      renderPage();
      expect(await screen.findByText("Content of chapter 101")).toBeVisible();

      fireEvent.click(screen.getByRole("button", { name: "Skip" }));
      expect(
        screen.getByTestId("academy-chapter-content-loading")
      ).toBeInTheDocument();
      expect(await screen.findByText("Content of chapter 102")).toBeVisible();
      expect(screen.queryByText("Content of chapter 101")).toBeNull();
    });

    it("cancels the previous chapter's request when moving on", async () => {
      const signals = [];
      academyService.getChapter.mockImplementation((id, { signal }) => {
        signals.push(signal);
        return new Promise(() => {});
      });
      renderPage();
      fireEvent.click(await screen.findByRole("button", { name: "Skip" }));
      await waitFor(() => expect(signals).toHaveLength(2));
      expect(signals[0].aborted).toBe(true);
    });

    it("shows a placeholder for a chapter without content", async () => {
      academyService.getChapter.mockResolvedValue({
        id: 101,
        content_html: null,
      });
      renderPage();
      expect(await screen.findByText(/being prepared/)).toBeInTheDocument();
    });

    it("shows a content error and retries", async () => {
      academyService.getChapter
        .mockRejectedValueOnce({ status: null, message: "Network Error" })
        .mockResolvedValueOnce({ id: 101, content_html: "<p>Back again</p>" });
      renderPage();

      expect(await screen.findByText("Network Error")).toBeInTheDocument();
      fireEvent.click(screen.getByRole("button", { name: "Try again" }));
      expect(await screen.findByText("Back again")).toBeInTheDocument();
    });
  });
});
