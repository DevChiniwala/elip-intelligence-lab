export const stages = [
  "saved",
  "preparing",
  "applied",
  "interviewing",
  "offer",
  "accepted",
  "rejected",
  "withdrawn",
];
export const reasons = [
  "too_much_frontend",
  "compensation_too_low",
  "wrong_location",
  "insufficient_depth",
  "wrong_company_stage",
  "seniority_mismatch",
  "no_longer_interested",
  "job_expired",
  "employer_rejected",
  "other",
];
export const categories = [
  "preferred_roles",
  "responsibilities",
  "technical_interests",
  "compensation",
  "employment_type",
  "work_location",
  "company_stage",
  "industry",
  "work_authorization",
  "dealbreakers",
  "aspirations",
];
export const canonical =
  "I want paid Applied AI roles at early-stage startups and remote work only.";
export const groups = [
  {
    name: "Career direction",
    keys: ["preferred_roles", "responsibilities", "aspirations"],
  },
  { name: "Skills & interests", keys: ["technical_interests"] },
  {
    name: "Working preferences",
    keys: ["work_location", "employment_type", "work_authorization"],
  },
  { name: "Compensation", keys: ["compensation"] },
  { name: "Dealbreakers", keys: ["dealbreakers"] },
  { name: "Company preferences", keys: ["company_stage", "industry"] },
];
