import { useEffect, useState } from "react";
import api from "../../lib/api";

export const getErrorDetail = (err, fallback) => {
  const detail = err?.response?.data?.detail;
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail) && detail[0]?.msg) {
    return detail[0].msg;
  }
  return fallback;
};

const PROFILE_FIELDS = [
  "first_name",
  "last_name",
  "password",
  "company_name",
  "company_type",
  "sector",
  "region_name",
  "countries",
  "job_role",
  "idh_business_unit",
  "commodities",
];

// Account payload shared by Academy sign-up and invitation completion
export const toProfilePayload = (values) =>
  PROFILE_FIELDS.reduce((payload, field) => {
    const value = values[field];
    payload[field] =
      typeof value === "string" && field !== "password" ? value.trim() : value;
    return payload;
  }, {});

// Ensure "IDH" is always offered in Organisation name autocomplete even if
// the IDC `company` table does not have an "IDH" row, and deduplicate entries.
export const ensureIdhCompanyOption = (names = []) => {
  const seen = new Set();
  const list = [];
  const append = (raw) => {
    if (typeof raw !== "string") {
      return;
    }
    const trimmed = raw.trim();
    if (!trimmed) {
      return;
    }
    const key = trimmed.toLowerCase();
    if (!seen.has(key)) {
      seen.add(key);
      list.push(trimmed);
    }
  };
  (Array.isArray(names) ? names : []).forEach(append);
  append("IDH");
  return list;
};

// Existing company names, suggested in the free-text Organisation field
export const useCompanyNames = () => {
  const [companyNames, setCompanyNames] = useState(() =>
    ensureIdhCompanyOption([])
  );
  useEffect(() => {
    let active = true;
    const request = api?.get?.("company/options");
    if (request && typeof request.then === "function") {
      request
        .then(({ data } = {}) => {
          if (active && Array.isArray(data)) {
            setCompanyNames(
              ensureIdhCompanyOption(data.map((company) => company.label))
            );
          }
        })
        // Suggestions still include "IDH" if the endpoint fails
        .catch(() => {});
    }
    return () => {
      active = false;
    };
  }, []);
  return companyNames;
};
