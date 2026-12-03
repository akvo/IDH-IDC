import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { Modal } from "antd";
import Jumbotron from "../components/Jumbotron";
import GetStarted from "../components/GetStarted";
import { UserState } from "../../../store";
import { defaultUserState } from "../../../store/user";
import { routePath } from "../../../components/route";

jest.mock("../../../hooks", () => ({
  useWindowDimensions: () => ({ isMobile: false, width: 1280, height: 800 }),
  useSignOut: () => jest.fn(),
}));

jest.mock("../../../components/utils", () => {
  const { showIdcAccessRequestModal } = jest.requireActual(
    "../../../components/utils/idcAccessModal"
  );
  return {
    showIdcAccessRequestModal,
    YouTubePlayer: () => <div data-testid="youtube-player" />,
  };
});

describe("IDC Landing CTA (Jumbotron & GetStarted)", () => {
  beforeEach(() => {
    UserState.update(() => ({ ...defaultUserState }));
    localStorage.clear();
  });

  const renderCTAs = () =>
    render(
      <MemoryRouter initialEntries={[routePath.idc.landing]}>
        <Jumbotron />
        <GetStarted />
      </MemoryRouter>
    );

  it("renders 'Log in to the calculator' links for unauthenticated visitors", () => {
    renderCTAs();
    const loginLinks = screen.getAllByRole("link", {
      name: /Log in to the calculator/i,
    });
    expect(loginLinks).toHaveLength(2);
    loginLinks.forEach((link) => {
      expect(link).toHaveAttribute(
        "href",
        `${routePath.idc.login}?from=idc_landing`
      );
    });
  });

  it("renders 'Request access to the calculator' and opens IDC access modal for Academy-only users", () => {
    const modalSpy = jest.spyOn(Modal, "info").mockImplementation(() => ({
      destroy: jest.fn(),
    }));

    UserState.update((s) => {
      s.id = 301;
      s.active = 1;
      s.isAuthenticated = true;
      s.tools = ["academy"];
    });

    renderCTAs();

    const requestButtons = screen.getAllByRole("button", {
      name: /Request access to the calculator/i,
    });
    expect(requestButtons).toHaveLength(2);

    fireEvent.click(requestButtons[0]);
    expect(modalSpy).toHaveBeenCalledTimes(1);

    fireEvent.click(requestButtons[1]);
    expect(modalSpy).toHaveBeenCalledTimes(2);

    modalSpy.mockRestore();
  });

  it("renders 'Sign out' in Jumbotron and 'Go to the calculator' in GetStarted for IDC users", () => {
    UserState.update((s) => {
      s.id = 302;
      s.active = 1;
      s.isAuthenticated = true;
      s.tools = ["idc", "academy"];
    });

    renderCTAs();

    expect(screen.getByText("Sign out")).toBeInTheDocument();
    const goToLink = screen.getByRole("link", {
      name: /Go to the calculator/i,
    });
    expect(goToLink).toHaveAttribute("href", routePath.idc.dashboard);
  });
});
