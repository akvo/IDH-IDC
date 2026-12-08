import React from "react";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import IncompleteProfileAlert, {
  isUserProfileIncomplete,
} from "../IncompleteProfileAlert";
import { UserState, defaultUserState } from "../../../store";

describe("IncompleteProfileAlert & isUserProfileIncomplete", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    act(() => {
      UserState.update(() => ({ ...defaultUserState }));
    });
  });

  describe("isUserProfileIncomplete Helper", () => {
    it("returns false when user is null, undefined, or empty", () => {
      expect(isUserProfileIncomplete(null)).toBe(false);
      expect(isUserProfileIncomplete()).toBe(false);
      expect(isUserProfileIncomplete({})).toBe(false);
    });

    it("returns false when user is logged out (id === 0)", () => {
      expect(isUserProfileIncomplete({ id: 0, fullname: "" })).toBe(false);
      expect(
        isUserProfileIncomplete({
          id: 0,
          fullname: "Guest",
          tools: ["idc"],
          company: null,
        })
      ).toBe(false);
    });

    it("returns true when logged-in user has null, undefined, or empty fullname", () => {
      expect(
        isUserProfileIncomplete({
          id: 1,
          fullname: null,
          tools: ["academy"],
          company_name: "Sustainable Co",
        })
      ).toBe(true);

      expect(
        isUserProfileIncomplete({
          id: 1,
          fullname: "",
          tools: ["academy"],
          company_name: "Sustainable Co",
        })
      ).toBe(true);

      expect(
        isUserProfileIncomplete({
          id: 1,
          fullname: "   ",
          tools: ["academy"],
          company_name: "Sustainable Co",
        })
      ).toBe(true);
    });

    it("returns true when IDC user is missing both company and company_name", () => {
      expect(
        isUserProfileIncomplete({
          id: 2,
          fullname: "IDC Farmer",
          tools: ["idc"],
          company: null,
          company_name: null,
        })
      ).toBe(true);

      expect(
        isUserProfileIncomplete({
          id: 2,
          fullname: "IDC Farmer",
          tools: ["idc"],
          company: null,
          company_name: "   ",
        })
      ).toBe(true);
    });

    const completeProfile = {
      company_name: "Coffee Innovators",
      sector: "Agriculture",
      region_name: "West Africa",
      countries: ["Ghana"],
      job_role: "Research",
      commodities: ["Cocoa"],
    };

    it("returns false when IDC user has company id or company_name and complete profile", () => {
      expect(
        isUserProfileIncomplete({
          id: 2,
          fullname: "IDC Farmer",
          tools: ["idc"],
          company: 15,
          company_name: null,
          user_profile: completeProfile,
        })
      ).toBe(false);

      expect(
        isUserProfileIncomplete({
          id: 2,
          fullname: "IDC Farmer",
          tools: ["idc"],
          company: null,
          company_name: "IDH Partner Org",
          user_profile: completeProfile,
        })
      ).toBe(false);
    });

    it("returns true when Academy-only user is missing company in user_profile and company_name", () => {
      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Academy Learner",
          tools: ["academy"],
          company: null,
          company_name: null,
          user_profile: null,
        })
      ).toBe(true);

      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Academy Learner",
          tools: ["academy"],
          company: null,
          company_name: "",
          user_profile: { ...completeProfile, company_name: "   " },
        })
      ).toBe(true);
    });

    it("returns false when Academy-only user has company_name and all mandatory profile fields", () => {
      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Academy Learner",
          tools: ["academy"],
          company: null,
          company_name: null,
          user_profile: completeProfile,
        })
      ).toBe(false);

      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Academy Learner",
          tools: ["academy"],
          company: null,
          company_name: "Tea Cooperatives Ltd",
          user_profile: {
            ...completeProfile,
            company_name: "Tea Cooperatives Ltd",
          },
        })
      ).toBe(false);
    });

    it("returns true when profile is missing sector, region, countries, job_role, or commodities", () => {
      // Missing sector
      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Learner",
          company_name: "Company",
          user_profile: { ...completeProfile, sector: null },
        })
      ).toBe(true);

      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Learner",
          company_name: "Company",
          user_profile: { ...completeProfile, sector: "   " },
        })
      ).toBe(true);

      // Missing region
      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Learner",
          company_name: "Company",
          user_profile: {
            ...completeProfile,
            region_name: null,
            region_id: null,
          },
        })
      ).toBe(true);

      // Region present via region_id
      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Learner",
          company_name: "Company",
          user_profile: {
            ...completeProfile,
            region_name: null,
            region_id: 15,
          },
        })
      ).toBe(false);

      // Missing commodities
      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Learner",
          company_name: "Company",
          user_profile: { ...completeProfile, commodities: [] },
        })
      ).toBe(true);

      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Learner",
          company_name: "Company",
          user_profile: { ...completeProfile, commodities: null },
        })
      ).toBe(true);

      // Missing countries
      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Learner",
          company_name: "Company",
          user_profile: { ...completeProfile, countries: [] },
        })
      ).toBe(true);

      // Missing job_role
      expect(
        isUserProfileIncomplete({
          id: 3,
          fullname: "Learner",
          company_name: "Company",
          user_profile: { ...completeProfile, job_role: "  " },
        })
      ).toBe(true);
    });

    it("evaluates dual-tool users requiring both fullname, company, and complete profile details", () => {
      expect(
        isUserProfileIncomplete({
          id: 4,
          fullname: "Dual Tool User",
          tools: ["idc", "academy"],
          company: null,
          company_name: null,
        })
      ).toBe(true);

      expect(
        isUserProfileIncomplete({
          id: 4,
          fullname: "Dual Tool User",
          tools: ["idc", "academy"],
          company: 20,
          company_name: "Global Agro",
          user_profile: completeProfile,
        })
      ).toBe(false);

      expect(
        isUserProfileIncomplete({
          id: 5,
          fullname: "Dual Tool Profile User",
          tools: ["idc", "academy"],
          company: null,
          company_name: null,
          user_profile: completeProfile,
        })
      ).toBe(false);

      expect(
        isUserProfileIncomplete({
          id: 6,
          fullname: "Internal Staff",
          tools: ["idc", "academy"],
          internal_user: true,
          company: null,
          company_name: null,
          user_profile: completeProfile,
          organisation_detail: { id: 1, name: "Akvo" },
        })
      ).toBe(false);
    });
  });

  describe("IncompleteProfileAlert Component", () => {
    const incompleteUser = {
      id: 10,
      fullname: "Incomplete User",
      email: "incomplete@example.com",
      role: "user",
      tools: ["academy"],
      company: null,
      company_name: null,
      user_profile: null,
      active: true,
    };

    const completeUser = {
      id: 11,
      fullname: "Complete User",
      email: "complete@example.com",
      role: "user",
      tools: ["academy"],
      company: null,
      company_name: "Full Organization",
      user_profile: {
        company_name: "Full Organization",
        sector: "Agriculture",
        region_name: "West Africa",
        countries: ["Ghana"],
        job_role: "Research",
        commodities: ["Cocoa"],
      },
      active: true,
    };

    const renderAlert = (props = {}, storeUser = null) => {
      if (storeUser) {
        act(() => {
          UserState.update((s) => {
            Object.assign(s, storeUser);
          });
        });
      }
      return render(
        <MemoryRouter>
          <IncompleteProfileAlert {...props} />
        </MemoryRouter>
      );
    };

    it("renders alert with data-testid='incomplete-profile-alert' when profile is incomplete (via store)", () => {
      renderAlert({}, incompleteUser);

      expect(
        screen.getByTestId("incomplete-profile-alert")
      ).toBeInTheDocument();
      expect(screen.getByText(/complete your profile/i)).toBeInTheDocument();
    });

    it("renders alert when profile is incomplete (via user prop)", () => {
      renderAlert({ user: incompleteUser });

      expect(
        screen.getByTestId("incomplete-profile-alert")
      ).toBeInTheDocument();
    });

    it("renders nothing when user is logged out (id === 0)", () => {
      renderAlert(
        {},
        {
          id: 0,
          fullname: "",
          active: false,
        }
      );

      expect(
        screen.queryByTestId("incomplete-profile-alert")
      ).not.toBeInTheDocument();
    });

    it("renders nothing when user profile is completely filled", () => {
      renderAlert({}, completeUser);

      expect(
        screen.queryByTestId("incomplete-profile-alert")
      ).not.toBeInTheDocument();
    });

    it("shows the missing details popup", () => {
      renderAlert({}, incompleteUser);

      const popup = screen.getByTestId("incomplete-profile-alert");
      expect(popup).toHaveTextContent("A few details are missing");
      expect(popup).toHaveTextContent(
        "Please complete your profile. A few details are missing."
      );
      expect(screen.getByText("Don’t show again")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Skip" })).toBeInTheDocument();
    });

    it.each([
      ["/income-driver-calculator/welcome", "/profile?edit=1"],
      ["/academy/overview", "/academy/profile?edit=1"],
    ])(
      "Complete now from %s opens %s and hides the popup for the session",
      (from, to) => {
        act(() => {
          UserState.update((s) => {
            Object.assign(s, incompleteUser);
          });
        });
        const Location = () => {
          const { pathname, search } = useLocation();
          return <div data-testid="location">{`${pathname}${search}`}</div>;
        };
        render(
          <MemoryRouter initialEntries={[from]}>
            <Location />
            <Routes>
              <Route path="*" element={<IncompleteProfileAlert />} />
            </Routes>
          </MemoryRouter>
        );

        fireEvent.click(screen.getByRole("button", { name: "Complete now" }));

        expect(screen.getByTestId("location")).toHaveTextContent(to);
        expect(
          sessionStorage.getItem(
            `idc_profile_alert_skipped_${incompleteUser.id}`
          )
        ).toBe("true");
      }
    );

    it("Skip hides it until the next login only", () => {
      renderAlert({}, incompleteUser);

      fireEvent.click(screen.getByRole("button", { name: "Skip" }));

      expect(
        sessionStorage.getItem(`idc_profile_alert_skipped_${incompleteUser.id}`)
      ).toBe("true");
      expect(
        localStorage.getItem(`idc_profile_alert_dismissed_${incompleteUser.id}`)
      ).toBeNull();
    });

    it("Skip with Don’t show again hides it for good", () => {
      renderAlert({}, incompleteUser);

      fireEvent.click(screen.getByTestId("checkbox-dont-show-again"));
      fireEvent.click(screen.getByRole("button", { name: "Skip" }));

      expect(
        localStorage.getItem(`idc_profile_alert_dismissed_${incompleteUser.id}`)
      ).toBe("true");
    });

    it.each([
      ["skipped this session", sessionStorage, "idc_profile_alert_skipped_"],
      ["set to never show", localStorage, "idc_profile_alert_dismissed_"],
    ])("stays hidden when %s", (_, storage, prefix) => {
      storage.setItem(`${prefix}${incompleteUser.id}`, "true");

      renderAlert({}, incompleteUser);

      expect(
        screen.queryByTestId("incomplete-profile-alert")
      ).not.toBeInTheDocument();
    });
  });
});
