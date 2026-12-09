describe("store/static profile presets and legacy fallbacks", () => {
  const originalMaster = global.window.master;

  afterEach(() => {
    global.window.master = originalMaster;
    jest.resetModules();
  });

  it("falls back to defaults when window.master profile lists are missing", () => {
    global.window.master = {};
    jest.resetModules();

    let staticModule;
    jest.isolateModules(() => {
      staticModule = require("../static");
    });

    expect(staticModule.PRESET_COMPANY_TYPES).toEqual(
      staticModule.DEFAULT_PRESET_COMPANY_TYPES
    );
    expect(staticModule.PRESET_SECTORS).toEqual(
      staticModule.DEFAULT_PRESET_SECTORS
    );
    expect(staticModule.PRESET_REGIONS).toEqual(
      staticModule.DEFAULT_PRESET_REGIONS
    );
    expect(staticModule.PRESET_JOB_ROLES).toEqual(
      staticModule.DEFAULT_PRESET_JOB_ROLES
    );
    expect(staticModule.PRESET_IDH_BUSINESS_UNITS).toEqual(
      staticModule.DEFAULT_PRESET_IDH_BUSINESS_UNITS
    );
    expect(staticModule.countryNameOptions).toEqual([]);
  });

  it("hydrates presets and filters active business units, commodities, and countries", () => {
    global.window.master = {
      profile_company_types: ["Custom Type"],
      profile_sectors: ["Custom Sector"],
      profile_regions: ["Custom Region"],
      profile_job_roles: ["Custom Role"],
      business_units: [
        { id: 1, name: "Legacy Unit", is_active: false },
        { id: 9, name: "Active Cocoa Unit", is_active: true },
        { id: 10, name: "Default Active Unit" },
      ],
      commodity_categories: [
        {
          id: 1,
          name: "Crop",
          commodities: [
            { id: 1001, name: "Cocoa", is_active: true },
            { id: 1035, name: "Vegetables", is_active: false },
            { id: 1002, name: "Avocado", is_active: true },
          ],
        },
        {
          id: 2,
          name: "Livestock",
          commodities: [{ id: 1018, name: "Milk", is_active: true }],
        },
      ],
      countries: [
        { value: 2, label: "Kenya" },
        { value: 1, label: "Ghana" },
        { value: 3, label: "Ghana" },
      ],
    };
    jest.resetModules();

    let staticModule;
    jest.isolateModules(() => {
      staticModule = require("../static");
    });

    expect(staticModule.PRESET_COMPANY_TYPES).toEqual(["Custom Type"]);
    expect(staticModule.PRESET_SECTORS).toEqual(["Custom Sector"]);
    expect(staticModule.PRESET_REGIONS).toEqual(["Custom Region"]);
    expect(staticModule.PRESET_JOB_ROLES).toEqual(["Custom Role"]);
    expect(staticModule.PRESET_IDH_BUSINESS_UNITS).toEqual([
      "Active Cocoa Unit",
      "Default Active Unit",
    ]);

    // Active commodities only for selectors; full list kept for legacy fallback
    expect(staticModule.commodities).toHaveLength(4);
    expect(staticModule.commodityNameOptions).toEqual([
      { label: "Avocado", value: "Avocado" },
      { label: "Cocoa", value: "Cocoa" },
      { label: "Milk", value: "Milk" },
    ]);
    expect(staticModule.focusCommodityOptions).toEqual([
      { label: "Cocoa", value: 1001 },
      { label: "Avocado", value: 1002 },
    ]);
    expect(staticModule.allFocusCommodityOptions).toEqual([
      { label: "Cocoa", value: 1001 },
      { label: "Vegetables", value: 1035 },
      { label: "Avocado", value: 1002 },
    ]);
    expect(staticModule.commodityOptions).toEqual([
      { label: "Cocoa", value: 1001 },
      { label: "Avocado", value: 1002 },
      { label: "Milk", value: 1018 },
    ]);
    expect(staticModule.allCommodityOptions).toHaveLength(4);
    expect(staticModule.countryNameOptions).toEqual([
      { label: "Ghana", value: "Ghana" },
      { label: "Kenya", value: "Kenya" },
    ]);
  });

  it("checks IDH email domains case-insensitively", () => {
    let staticModule;
    jest.isolateModules(() => {
      staticModule = require("../static");
    });

    expect(staticModule.isIdhEmail("alice@idhtrade.org")).toBe(true);
    expect(staticModule.isIdhEmail("  BOB@IDH.ORG ")).toBe(true);
    expect(staticModule.isIdhEmail("partner@notidhtrade.org")).toBe(false);
    expect(staticModule.isIdhEmail("partner@example.com")).toBe(false);
    expect(staticModule.isIdhEmail(null)).toBe(false);

    expect(staticModule.isIdhOrganisation("IDH")).toBe(true);
    expect(staticModule.isIdhOrganisation("  idh ")).toBe(true);
    expect(staticModule.isIdhOrganisation("Siddharth Farms")).toBe(false);
    expect(staticModule.isIdhOrganisation("IDH Partner")).toBe(false);
    expect(staticModule.isIdhOrganisation("Olam")).toBe(false);
    expect(staticModule.isIdhOrganisation(null)).toBe(false);

    expect(
      staticModule.isIdhLearner({
        email: "ext@coop.org",
        internalUser: false,
        companyName: "IDH",
      })
    ).toBe(true);
    expect(
      staticModule.isIdhLearner({
        email: "ext@coop.org",
        internalUser: false,
        companyName: "IDH Partner",
      })
    ).toBe(false);
    expect(
      staticModule.isIdhLearner({
        email: "staff@idhtrade.org",
        internalUser: false,
        companyName: "Olam",
      })
    ).toBe(true);
    expect(
      staticModule.isIdhLearner({
        email: "ext@coop.org",
        internalUser: true,
        companyName: "Olam",
      })
    ).toBe(true);
  });

  it("includes inactive selected values without duplicates via getOptionsWithInactiveFallback", () => {
    let staticModule;
    jest.isolateModules(() => {
      staticModule = require("../static");
    });

    const active = [{ label: "Cocoa", value: 1001 }];
    const all = [
      { label: "Cocoa", value: 1001 },
      { label: "Vegetables", value: 1035 },
      { label: "Corn", value: 1040 },
    ];

    expect(staticModule.getOptionsWithInactiveFallback(active, all, null)).toBe(
      active
    );
    expect(
      staticModule.getOptionsWithInactiveFallback(
        active,
        all,
        [1035, 1001, 1035]
      )
    ).toEqual([
      { label: "Cocoa", value: 1001 },
      { label: "Vegetables", value: 1035 },
    ]);
    expect(
      staticModule.getOptionsWithFallback(["Alpha", "Beta"], "Gamma")
    ).toEqual([
      { label: "Gamma", value: "Gamma" },
      { label: "Alpha", value: "Alpha" },
      { label: "Beta", value: "Beta" },
    ]);
  });
});
