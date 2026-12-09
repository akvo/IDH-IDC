import { routePath } from "../components/route";
import Step1Img from "../assets/images/idc/step1.png";
import Step2Img from "../assets/images/idc/step2.png";
import Step3Img from "../assets/images/idc/step3.png";
import Step4Img from "../assets/images/idc/step4.png";
import Step5Img from "../assets/images/idc/step5.png";

export const adminRole = ["super_admin", "admin"];
// export const nonAdminRole = ["editor", "viewer", "user"];
export const nonAdminRole = ["user"];
export const allUserRole = [...adminRole, ...nonAdminRole];
export const businessUnitRole = ["admin", "member"];
export const casePermission = ["edit", "view"];
export const businessUnitRequiredForRole = ["admin", "editor", "viewer"];

export const disableLandUnitFieldForCommodityTypes = ["livestock"];
export const disableIncomeDriversFieldForCommodityTypes = ["timber"];
export const excludeCommodityTypesFromPrimaryCrop = ["livestock", "timber"];

export const areaUnitOptions = [
  {
    label: "Hectares",
    value: "hectares",
  },
  {
    label: "Acres",
    value: "acres",
  },
  {
    label: "Cubic Metres",
    value: "cubic-metres",
  },
  {
    label: "Cubic Feet",
    value: "cubic-feet",
  },
  {
    label: "Cubic Yards",
    value: "cubic-yards",
  },
  {
    label: "Square Feet",
    value: "square-feet",
  },
  {
    label: "Square Meter",
    value: "square-meter",
  },
];

export const volumeUnitOptions = [
  {
    label: "Kilograms",
    value: "kilograms",
  },
  {
    label: "Grams",
    value: "grams",
  },
  {
    label: "Litres",
    value: "litres",
  },
  {
    label: "Kilolitres",
    value: "kilolitres",
  },
  {
    label: "Barrels",
    value: "barrels",
  },
  {
    label: "Bags",
    value: "bags",
  },
  {
    label: "Tons",
    value: "tons",
  },
];

const commodityCategories = window.master?.commodity_categories || [];
export const commodities = commodityCategories
  ? commodityCategories.reduce(
      (acc, category) => [
        ...acc,
        ...category.commodities.map((c) => ({
          ...c,
          category: category.name.toLowerCase(),
        })),
      ],
      []
    )
  : [];

const activeCommodities = commodities.filter((c) => c.is_active !== false);

// create focus/primary commodities filtered by excludeCommodityTypesFromPrimaryCrop
export const allFocusCommodityOptions = commodities
  .filter(
    (c) =>
      !excludeCommodityTypesFromPrimaryCrop.includes(c.category.toLowerCase())
  )
  .map((commodity) => ({
    label: commodity.name,
    value: commodity.id,
  }));

export const focusCommodityOptions = activeCommodities
  .filter(
    (c) =>
      !excludeCommodityTypesFromPrimaryCrop.includes(c.category.toLowerCase())
  )
  .map((commodity) => ({
    label: commodity.name,
    value: commodity.id,
  }));

export const allCommodityOptions = commodities.map((commodity) => ({
  label: commodity.name,
  value: commodity.id,
}));

export const commodityOptions = activeCommodities.map((commodity) => ({
  label: commodity.name,
  value: commodity.id,
}));

// Commodity names for profile fields, which store names rather than ids
export const commodityNameOptions = [
  ...new Set(
    activeCommodities.map((commodity) => commodity.name).filter(Boolean)
  ),
]
  .sort((a, b) => a.localeCompare(b))
  .map((name) => ({ label: name, value: name }));

// Profile presets shared by the Academy profile, Academy sign-up and IDC
// invitation forms, hydrated from window.master when available
export const DEFAULT_PRESET_COMPANY_TYPES = [
  "Private Sector",
  "NGO",
  "Government / Public Sector",
  "Cooperative / Farmer Organization",
  "Research / Academia",
  "Financial Institution",
  "Multilateral / Donor",
  "Consultancy",
  "Other",
];

export const DEFAULT_PRESET_SECTORS = [
  "Agriculture",
  "Food & Beverage",
  "Apparel & Textiles",
  "Retail & Consumer Goods",
  "Financial Services",
  "Development & Philanthropy",
  "Technology & Data",
  "Other",
];

export const DEFAULT_PRESET_REGIONS = [
  "Global",
  "West Africa",
  "East Africa",
  "Southern Africa",
  "Latin America & Caribbean",
  "Southeast Asia",
  "South Asia",
  "East Asia",
  "Europe",
  "North America",
  "Middle East & North Africa",
];

export const DEFAULT_PRESET_JOB_ROLES = [
  "Sustainability / Impact",
  "Sourcing / Procurement",
  "Programme / Project management",
  "Monitoring, evaluation and learning",
  "Research",
  "Finance",
  "Management / Leadership",
  "Other",
];

export const DEFAULT_PRESET_IDH_BUSINESS_UNITS = [
  "Africa Food System Transformation",
  "(Business) Partnerships",
  "Climate & Nature",
  "Cocoa",
  "Coffee",
  "Cotton",
  "Dutch Action Plan",
  "IDH Solutions",
  "Income, Jobs & GESI",
  "India Market",
  "IDH Invest",
  "Knowledge & Data",
  "LABS",
  "Monitoring & Evaluation",
  "Palm",
];

export const resolveMasterList = (masterList, fallback) => {
  if (!Array.isArray(masterList) || masterList.length === 0) {
    return fallback;
  }
  const cleaned = masterList
    .filter((item) => typeof item === "string" && item.trim())
    .map((item) => item.trim());
  return cleaned.length > 0 ? cleaned : fallback;
};

export const PRESET_COMPANY_TYPES = resolveMasterList(
  window.master?.profile_company_types,
  DEFAULT_PRESET_COMPANY_TYPES
);

export const PRESET_SECTORS = resolveMasterList(
  window.master?.profile_sectors,
  DEFAULT_PRESET_SECTORS
);

export const PRESET_REGIONS = resolveMasterList(
  window.master?.profile_regions,
  DEFAULT_PRESET_REGIONS
);

export const PRESET_JOB_ROLES = resolveMasterList(
  window.master?.profile_job_roles,
  DEFAULT_PRESET_JOB_ROLES
);

export const PRESET_IDH_BUSINESS_UNITS = resolveMasterList(
  (window.master?.business_units || [])
    .filter((bu) => bu?.is_active !== false)
    .map((bu) => bu?.name),
  DEFAULT_PRESET_IDH_BUSINESS_UNITS
);

export const IDH_EMAIL_DOMAINS = ["@idhtrade.org", "@idh.org"];
export const IDH_ORGANISATION_NAMES = ["idh"];

export const isIdhEmail = (email) => {
  if (typeof email !== "string") {
    return false;
  }
  const normalized = email.trim().toLowerCase();
  return IDH_EMAIL_DOMAINS.some((domain) => normalized.endsWith(domain));
};

// Exact (trimmed, case-insensitive) match so partner orgs like "IDH Partner"
// or "Siddharth" do not trigger IDH Business Unit selection.
export const isIdhOrganisation = (companyName) => {
  if (typeof companyName !== "string") {
    return false;
  }
  return IDH_ORGANISATION_NAMES.includes(companyName.trim().toLowerCase());
};

export const isIdhLearner = ({
  email = "",
  internalUser = false,
  companyName = "",
} = {}) =>
  Boolean(internalUser || isIdhEmail(email) || isIdhOrganisation(companyName));

// Select options for a preset list. A saved value outside the presets is
// prepended so it still shows as selected.
export const getOptionsWithFallback = (presets, currentValue) => {
  const options = presets.map((item) => ({ label: item, value: item }));
  if (
    currentValue &&
    typeof currentValue === "string" &&
    currentValue.trim() &&
    !presets.some((p) => p.toLowerCase() === currentValue.trim().toLowerCase())
  ) {
    return [
      { label: currentValue.trim(), value: currentValue.trim() },
      ...options,
    ];
  }
  return options;
};

// Include legacy inactive options if they are already selected on the record
export const getOptionsWithInactiveFallback = (
  activeOptions = [],
  allOptions = [],
  selectedValues = []
) => {
  const normalizedSelected = (
    Array.isArray(selectedValues) ? selectedValues : [selectedValues]
  ).filter((val) => val !== null && typeof val !== "undefined" && val !== "");
  if (normalizedSelected.length === 0) {
    return activeOptions;
  }
  const activeValues = new Set(activeOptions.map((opt) => opt.value));
  const extras = [];
  normalizedSelected.forEach((selectedValue) => {
    if (
      activeValues.has(selectedValue) ||
      extras.some((opt) => opt.value === selectedValue)
    ) {
      return;
    }
    const match = allOptions.find((opt) => opt.value === selectedValue);
    if (match) {
      extras.push(match);
    }
  });
  return extras.length > 0 ? [...activeOptions, ...extras] : activeOptions;
};

export const currencyOptions = window.master?.currencies || [];
export const countryOptions = window.master?.countries || [];
export const countryNameOptions = [
  ...new Set(
    (window.master?.countries || [])
      .map((c) =>
        (typeof c === "string" ? c : c?.label || c?.name || "").trim()
      )
      .filter(Boolean)
  ),
]
  .sort((a, b) => a.localeCompare(b))
  .map((name) => ({ label: name, value: name }));

export const yesNoOptions = [
  {
    label: "Yes",
    value: 1,
  },
  {
    label: "No",
    value: 0,
  },
];

export const tagOptions = [
  {
    label: "Smallholder",
    value: "smallholder",
  },
  {
    label: "Large Scale",
    value: "large-scale",
  },
  {
    label: "Plantation",
    value: "plantation",
  },
  {
    label: "Processing",
    value: "processing",
  },
  {
    label: "Trading",
    value: "trading",
  },
  {
    label: "Retail",
    value: "retail",
  },
  {
    label: "Other",
    value: "other",
  },
];

export const reportingPeriod = [
  {
    label: "Per Season",
    value: "per-season",
  },
  {
    label: "Per Year",
    value: "per-year",
  },
];

export const diversifiedIncomeTooltipText =
  "The majority of farmer households also earn an income from other sources than the primary commodity. This can be income from other crops, livestock, income earned from off-farm labour or non-farm non labour sources (e.g. remittances, government transfers).";

export const CaseStatusEnum = {
  COMPLETED: 1,
  INCOMPLETED: 0,
};

export const caseStepItems = [
  {
    title: "Set an income target",
    description: "Use a living income benchmark or set a custom target.",
    image: Step1Img,
  },
  {
    title: "Enter your income data",
    description:
      "Enter current and feasible data for the five income drivers and its subcomponents for each segment.",
    image: Step2Img,
  },
  {
    title: "Understand the income gap",
    description:
      "Explore the current income situation and the gap to reach your income target.",
    image: Step3Img,
  },
  {
    title: "Assess impact of mitigation strategies",
    description:
      "Analyse which drivers have the greatest impact on income, and how to close the gap.",
    image: Step4Img,
  },
  {
    title: "Closing the gap",
    description:
      "Create scenarios and visualise their effectiveness in closing the gap.",
    image: Step5Img,
  },
];

// update value "incomedrivercalculator.idhtrade.org" or "localhost"
export const PROD_HOST = "incomedrivercalculator.idhtrade.org";

// TODO:: update to new-case step link (/cases)
// handled by hostname to enable new case step in dev mode
// update value "/old-cases" or "/cases"
export const LINK_TO_CASE_PROD = routePath.idc.cases;
