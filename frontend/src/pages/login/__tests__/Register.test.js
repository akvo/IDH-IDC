import React from "react";
import {
  act,
  render,
  screen,
  fireEvent,
  waitFor,
  within,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { message } from "antd";
import Register, { RESEND_COOLDOWN_MS } from "../Register";
import { api } from "../../../lib";

jest.mock("../../../lib/api", () => ({
  post: jest.fn(),
  get: jest.fn(),
}));

jest.setTimeout(30000);

jest.mock("../../../store/static", () => ({
  ...jest.requireActual("../../../store/static"),
  commodityNameOptions: [
    { label: "Cocoa", value: "Cocoa" },
    { label: "Coffee", value: "Coffee" },
  ],
  countryNameOptions: [
    { label: "Ghana", value: "Ghana" },
    { label: "Kenya", value: "Kenya" },
  ],
}));

// Lets pending fetches and async form validation finish inside act()
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve)));

const renderComponent = async () => {
  render(
    <MemoryRouter initialEntries={["/register"]}>
      <Register />
    </MemoryRouter>
  );
  await settle();
};

const type = (testId, value) =>
  fireEvent.change(screen.getByTestId(testId), { target: { value } });

const chooseOption = async (label, optionText) => {
  const select = screen.getByLabelText(label).closest(".ant-select");
  fireEvent.mouseDown(select.querySelector(".ant-select-selector"));
  const matches = await screen.findAllByText(optionText, {
    selector: ".ant-select-item-option-content",
  });
  const target =
    matches.find((el) => !el.closest(".ant-select-dropdown-hidden")) ||
    matches[matches.length - 1];
  fireEvent.click(target);
};

const fillValidForm = async () => {
  type("input-first-name", "Jane");
  type("input-last-name", "Doe");
  type("input-email", " jane@coop.org ");
  type("input-password", "Password123!");
  type("input-company-name", "Coop Western");
  await chooseOption("Organisation type*", "Cooperative / Farmer Organization");
  await chooseOption("Sector*", "Agriculture");
  await chooseOption("Primary region*", "West Africa");
  await chooseOption("Country*", "Ghana");
  await chooseOption("Role*", "Sustainability / Impact");
  await chooseOption("Main commodity(ies)*", "Cocoa");
  await chooseOption("Main commodity(ies)*", "Coffee");
  fireEvent.click(screen.getByTestId("checkbox-data-security"));
};

const submit = () => fireEvent.click(screen.getByTestId("button-register"));

describe("Register (Academy self sign-up)", () => {
  let toastError;

  beforeEach(() => {
    jest.clearAllMocks();
    toastError = jest.spyOn(message, "error").mockImplementation(() => {});
    api.get.mockResolvedValue({
      data: [
        { value: 1, label: "Coop Western" },
        { value: 2, label: "Olam" },
      ],
    });
    api.post.mockResolvedValue({ data: { message: "ok" } });
  });

  afterEach(() => {
    toastError.mockRestore();
  });

  it("renders the sign-up form and the Toolkit info cards", async () => {
    await renderComponent();

    expect(
      screen.getByRole("heading", { name: "No account yet?" })
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Creating an account is free and takes a few minutes/, {
        selector: ".login-intro-copy",
      })
    ).toBeInTheDocument();
    [
      "First name*",
      "Last name*",
      "Email*",
      "Password*",
      "Organisation name*",
      "Organisation type*",
      "Sector*",
      "Primary region*",
      "Country*",
      "Role*",
      "Main commodity(ies)*",
    ].forEach((label) => {
      expect(screen.getByLabelText(label)).toBeInTheDocument();
    });
    expect(screen.queryByTestId("select-idh-business-unit")).toBeNull();
    expect(
      screen.getByRole("button", { name: "Get started" })
    ).toBeInTheDocument();
    expect(screen.getByTestId("link-login")).toHaveAttribute("href", "/login");

    const cards = within(screen.getByTestId("additional-text-block"));
    expect(cards.getByText("Living Income Academy")).toBeInTheDocument();
    expect(cards.getByText("(invitation only)")).toBeInTheDocument();
    expect(
      cards.getByText(/An IDC account also gives you access/)
    ).toBeInTheDocument();
    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith("company/options")
    );
  });

  it("suggests existing organisations while typing", async () => {
    await renderComponent();
    await waitFor(() => expect(api.get).toHaveBeenCalled());

    const input = screen.getByTestId("input-company-name");
    fireEvent.focus(input);
    type("input-company-name", "coop");

    expect(
      await screen.findByText("Coop Western", {
        selector: ".ant-select-item-option-content",
      })
    ).toBeInTheDocument();
    expect(
      screen.queryByText("Olam", {
        selector: ".ant-select-item-option-content",
      })
    ).toBeNull();

    // "IDH" is always offered in autocomplete even when /company/options omits it
    type("input-company-name", "idh");
    expect(
      await screen.findByText("IDH", {
        selector: ".ant-select-item-option-content",
      })
    ).toBeInTheDocument();
  });

  it("updates the password hint as the user types", async () => {
    await renderComponent();
    const hint = screen.getByTestId("password-hint");
    expect(hint).toHaveTextContent(
      "At least 8 characters, with an uppercase and a lowercase letter, a number and a symbol."
    );

    type("input-password", "abc");
    expect(hint).toHaveTextContent(
      "Still needed: an uppercase letter, a number, a symbol, at least 8 characters."
    );

    type("input-password", "Password123!");
    expect(hint).toHaveTextContent("Meets all the password rules.");
    await settle();
  });

  it("blocks submission until every required field is valid", async () => {
    await renderComponent();
    type("input-email", "not-an-email");
    type("input-password", "weak");
    submit();

    expect(
      await screen.findByText("Please enter your first name")
    ).toBeInTheDocument();
    [
      "Please enter your last name",
      "Please enter a valid email address",
      "The password doesn’t meet the rules",
      "Please enter your organisation",
      "Please select an organisation type",
      "Please select a sector",
      "Please select a primary region",
      "Please select at least one country",
      "Please select a role",
      "Please select at least one commodity",
      "Please agree to the Data Security Provision",
    ].forEach((error) => {
      expect(screen.getByText(error)).toBeInTheDocument();
    });
    expect(api.post).not.toHaveBeenCalled();
  });

  it("registers, clears the form and asks to confirm the email", async () => {
    await renderComponent();
    await fillValidForm();
    submit();

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("user/register-academy", {
        first_name: "Jane",
        last_name: "Doe",
        email: "jane@coop.org",
        password: "Password123!",
        company_name: "Coop Western",
        company_type: "Cooperative / Farmer Organization",
        sector: "Agriculture",
        region_name: "West Africa",
        countries: ["Ghana"],
        job_role: "Sustainability / Impact",
        commodities: ["Cocoa", "Coffee"],
      })
    );
    expect(await screen.findByTestId("login-alert-warning")).toHaveTextContent(
      "Please confirm your email address first. We sent a link to jane@coop.org when you signed up. Can’t find it? Check your spam folder or"
    );
    expect(screen.getByTestId("register-title")).toBeVisible();
    expect(screen.getByTestId("input-email")).toHaveValue("");
    expect(screen.getByTestId("input-first-name")).toHaveValue("");
  });

  it("resends the verification link, then waits 30 seconds", async () => {
    await renderComponent();
    await fillValidForm();
    submit();
    const resend = await screen.findByTestId("button-resend-verification");

    api.post.mockClear();
    jest.useFakeTimers();
    try {
      fireEvent.click(resend);

      await waitFor(() =>
        expect(api.post).toHaveBeenCalledWith("user/resend-verification", {
          email: "jane@coop.org",
        })
      );
      expect(
        await screen.findByTestId("toast-resend-success")
      ).toHaveTextContent("We sent a new verification link to jane@coop.org.");
      // No new link can be requested during the cooldown
      expect(screen.queryByTestId("button-resend-verification")).toBeNull();

      act(() => jest.advanceTimersByTime(RESEND_COOLDOWN_MS - 1));
      expect(screen.queryByTestId("button-resend-verification")).toBeNull();

      act(() => jest.advanceTimersByTime(1));
      expect(
        screen.getByTestId("button-resend-verification")
      ).toBeInTheDocument();
      expect(api.post).toHaveBeenCalledTimes(1);
    } finally {
      jest.useRealTimers();
    }
  });

  it("goes back to the form to correct the email", async () => {
    await renderComponent();
    await fillValidForm();
    submit();
    await screen.findByTestId("login-alert-warning");
    expect(screen.getByTestId("link-toast-login")).toHaveAttribute(
      "href",
      "/login"
    );

    fireEvent.click(screen.getByTestId("button-change-email"));

    expect(screen.queryByTestId("login-alert-warning")).toBeNull();
    expect(screen.getByTestId("input-email")).toHaveValue("jane@coop.org");
    expect(screen.getByTestId("input-email")).toHaveFocus();
  });

  it("toasts a failed resend and lets the user try again", async () => {
    await renderComponent();
    await fillValidForm();
    submit();
    const resend = await screen.findByTestId("button-resend-verification");

    api.post.mockRejectedValueOnce({ response: { status: 500 } });
    fireEvent.click(resend);

    await waitFor(() =>
      expect(toastError).toHaveBeenCalledWith(
        "We couldn’t send a new link. Please try again."
      )
    );
    expect(screen.getByTestId("button-resend-verification")).not.toBeDisabled();
  });

  it("shows the API error when the email is already registered", async () => {
    api.post.mockRejectedValueOnce({
      response: {
        status: 409,
        data: { detail: "User jane@coop.org already exists." },
      },
    });
    await renderComponent();
    await fillValidForm();
    submit();

    await waitFor(() =>
      expect(toastError).toHaveBeenCalledWith(
        "User jane@coop.org already exists."
      )
    );
    expect(screen.queryByTestId("login-alert-warning")).toBeNull();
  });

  it("shows IDH Business Unit only for IDH emails and submits it when selected", async () => {
    await renderComponent();
    expect(screen.queryByTestId("select-idh-business-unit")).toBeNull();

    type("input-email", "staff@idhtrade.org");
    expect(
      await screen.findByTestId("select-idh-business-unit")
    ).toBeInTheDocument();

    type("input-first-name", "Staff");
    type("input-last-name", "User");
    type("input-password", "Password123!");
    type("input-company-name", "IDH");
    await chooseOption("Organisation type*", "NGO");
    await chooseOption("Sector*", "Agriculture");
    await chooseOption("Primary region*", "Europe");
    await chooseOption("Country*", "Kenya");
    await chooseOption("Role*", "Research");
    await chooseOption("IDH Business Unit", "Climate & Nature");
    await chooseOption("Main commodity(ies)*", "Cocoa");
    fireEvent.click(screen.getByTestId("checkbox-data-security"));
    submit();

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith(
        "user/register-academy",
        expect.objectContaining({
          email: "staff@idhtrade.org",
          idh_business_unit: "Climate & Nature",
        })
      )
    );
  });

  it("shows IDH Business Unit for external emails when Organisation name is exact IDH", async () => {
    await renderComponent();
    type("input-email", "learner@gmail.com");
    expect(screen.queryByTestId("select-idh-business-unit")).toBeNull();

    // Prefix/partial partner names must not trigger IDH Business Unit
    type("input-company-name", "IDH Partner");
    await settle();
    expect(screen.queryByTestId("select-idh-business-unit")).toBeNull();

    // Exact "IDH" unlocks IDH Business Unit and includes it on submit
    type("input-company-name", "IDH");
    expect(
      await screen.findByTestId("select-idh-business-unit")
    ).toBeInTheDocument();

    type("input-first-name", "External");
    type("input-last-name", "Learner");
    type("input-password", "Password123!");
    await chooseOption("Organisation type*", "NGO");
    await chooseOption("Sector*", "Agriculture");
    await chooseOption("Primary region*", "Europe");
    await chooseOption("Country*", "Kenya");
    await chooseOption("Role*", "Research");
    await chooseOption("IDH Business Unit", "Climate & Nature");
    await chooseOption("Main commodity(ies)*", "Cocoa");
    fireEvent.click(screen.getByTestId("checkbox-data-security"));
    submit();

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith(
        "user/register-academy",
        expect.objectContaining({
          email: "learner@gmail.com",
          company_name: "IDH",
          idh_business_unit: "Climate & Nature",
        })
      )
    );
  });

  it("shows the first validation message from a 422", async () => {
    api.post.mockRejectedValueOnce({
      response: {
        status: 422,
        data: { detail: [{ msg: "Company name cannot be empty" }] },
      },
    });
    await renderComponent();
    await fillValidForm();
    submit();

    await waitFor(() =>
      expect(toastError).toHaveBeenCalledWith("Company name cannot be empty")
    );
  });
});
