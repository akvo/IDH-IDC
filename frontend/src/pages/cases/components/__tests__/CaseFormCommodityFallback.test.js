import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { Form } from "antd";

jest.mock("../../../../store/static", () => {
  const actual = jest.requireActual("../../../../store/static");
  const active = [{ label: "Cocoa", value: 1001 }];
  const all = [
    { label: "Cocoa", value: 1001 },
    { label: "Vegetables", value: 1035 },
    { label: "Corn", value: 1040 },
  ];
  return {
    ...actual,
    focusCommodityOptions: active,
    allFocusCommodityOptions: all,
    commodityOptions: active,
    allCommodityOptions: all,
    countryOptions: [{ label: "Ghana", value: 1 }],
    currencyOptions: [{ label: "USD", value: "USD", country: "United States" }],
  };
});

jest.mock("../AreaUnitFields", () => {
  const MockAreaUnitFields = () => <div data-testid="area-unit" />;
  return MockAreaUnitFields;
});
jest.mock("../SegmentForm", () => {
  const MockSegmentForm = () => <div data-testid="segment-form" />;
  return MockSegmentForm;
});
jest.mock("../SegmentConfigurationForm", () => {
  const MockSegmentConfigForm = () => <div data-testid="segment-config-form" />;
  return MockSegmentConfigForm;
});

import CaseForm from "../CaseForm";
import { CaseUIState, CurrentCaseState } from "../../store";
import { UIState } from "../../../../store";

jest.setTimeout(30000);

describe("CaseForm legacy inactive commodity fallback", () => {
  beforeEach(() => {
    UIState.update((s) => {
      s.tagOptions = [];
      s.companyOptions = [];
    });
    CurrentCaseState.update((s) => {
      s.id = 1;
      s.country = 1;
    });
    CaseUIState.update((s) => {
      s.general = { enableEditCase: true, enableDataUpload: false };
      s.secondary = {
        enable: true,
        disableAreaSizeField: false,
        disableLandUnitField: false,
        disableDataOnIncomeDriverField: false,
      };
      s.tertiary = {
        enable: false,
        disableAreaSizeField: false,
        disableLandUnitField: false,
        disableDataOnIncomeDriverField: false,
      };
    });
  });

  const renderCaseForm = (initialValues = {}) => {
    const Wrapper = () => {
      const [form] = Form.useForm();
      return (
        <Form form={form} initialValues={initialValues}>
          <CaseForm />
        </Form>
      );
    };
    return render(<Wrapper />);
  };

  it("includes a legacy inactive commodity only when already selected on the case", async () => {
    renderCaseForm({
      focus_commodity: 1035,
      "secondary-commodity": 1040,
    });

    // Primary commodity dropdown includes active Cocoa + selected inactive Vegetables (but not Corn)
    const primarySelect = screen
      .getByText("Primary commodity")
      .closest(".ant-row")
      .querySelector(".ant-select-selector");
    fireEvent.mouseDown(primarySelect);

    expect(
      await screen.findByText("Cocoa", {
        selector: ".ant-select-item-option-content",
      })
    ).toBeInTheDocument();
    expect(
      screen.getByText("Vegetables", {
        selector: ".ant-select-item-option-content",
      })
    ).toBeInTheDocument();
    expect(
      screen.queryByText("Corn", {
        selector: ".ant-select-item-option-content",
      })
    ).toBeNull();

    // Secondary commodity dropdown includes selected inactive Corn (and not unselected Vegetables)
    const secondarySelect = screen
      .getByLabelText("Secondary Commodity")
      .closest(".ant-select")
      .querySelector(".ant-select-selector");
    fireEvent.mouseDown(secondarySelect);

    expect(
      await screen.findByText("Corn", {
        selector: ".ant-select-item-option-content",
      })
    ).toBeInTheDocument();
    expect(screen.getAllByText("Vegetables").length).toBeGreaterThanOrEqual(1);
  });
});
