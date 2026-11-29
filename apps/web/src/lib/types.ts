export type Preference = {
  id: string;
  version_id: string;
  category: string;
  value: string[];
  constraint_type: "hard" | "soft";
  confidence: number;
  source_type: string;
  source_text: string;
  source_reference?: string;
  valid_from: string;
  valid_to: string | null;
  recorded_at: string;
  superseded_at: string | null;
  version: number;
  status: string;
};
export type Change = {
  operation?: "replace" | "add" | "remove";
  category: string;
  value: string[];
  constraint_type: "hard" | "soft";
  source_text: string;
  source_type?: string;
  confidence?: number;
  valid_to?: string | null;
};
export type Job = {
  id: string;
  title: string;
  company: string;
  description: string;
  required_skills: string[];
  preferred_skills: string[];
  work_mode: string | null;
  location: string | null;
  salary_min: number | null;
  salary_max: number | null;
  company_stage: string;
  seniority: string;
  employment_type: string;
  posted_date: string;
  synthetic: boolean;
  manual?: boolean;
  focus: string;
  work_authorization?: string | null;
  expired?: boolean;
  source?: { type: string; reference: string; url: string | null };
};

export type ConversationSummary = {
  id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
};
export type CareerTurn = {
  id: string;
  text: string;
  created_at: string;
  scope?: "remember" | "search" | "recall";
  base_revision?: number;
  assistant_text?: string;
  mode?: string;
  preferences?: Change[];
  items?: CareerItemInput[];
  issues?: string[];
  memory_results?: MemoryRecall;
  prior_preferences?: Preference[];
  remembered_preferences?: Preference[];
  clarification?: string | null;
  draft_status?: string;
  matches?: Pick<
    Matches,
    "results" | "eligible_count" | "revision" | "retrieval_backend"
  > & {
    run_id: string;
    search_context: NonNullable<Matches["search_context"]>;
  };
  verification_count?: number;
  excluded_count?: number;
};
export type ConversationDetail = {
  id: string;
  revision: number;
  messages: CareerTurn[];
  next_cursor?: string | null;
};
export type CareerItemInput = {
  id?: string;
  kind:
    | "skill"
    | "project"
    | "experience"
    | "achievement"
    | "education"
    | "goal"
    | "context"
    | "avoidance";
  title: string;
  text: string;
  terms: string[];
  claim_type:
    "experienced" | "learning" | "interest" | "aspiration" | "context";
  constraint_type: "hard" | "soft";
  target: "role" | "skill" | "industry" | "keyword";
  source_type: string;
  source_text: string;
  source_reference?: string | null;
  valid_from?: string | null;
  valid_to?: string | null;
  operation: "create" | "update" | "retract";
};
export type CareerItem = CareerItemInput & {
  id: string;
  version: number;
  version_id: string;
  status: string;
  recorded_at: string;
  superseded_at: string | null;
};
export type MemoryRecall = {
  results: {
    id: string;
    reference: string;
    record_id: string;
    title: string;
    quote: string;
    state: string;
    source_kind: string;
    source_reference?: string;
    version?: number;
    recorded_at: string;
    matched_terms: string[];
  }[];
  scope: string;
  total: number;
  retrieval_ms: number;
  index: { documents: number; complete: boolean };
  method: string;
};
export type MemoryPreviewHandler = (
  changes: Change[],
  suggestionId?: string,
  items?: CareerItemInput[],
) => void;
export type ResumeChange = {
  id: "summary" | "skills" | "benchmark";
  label: string;
  original: string;
  suggested: string;
  reason: string;
  source_reference: string;
  decision: "pending" | "apply" | "keep";
  guard: {
    passed: boolean;
    claims_checked: number;
    factual_changes: { field: string }[];
  };
};
export type ResumeSummary = {
  id: string;
  version: number;
  created_at: string;
  job: Job;
  reviewed: number;
  change_count: number;
};
export type ResumeReview = {
  id: string;
  version: number;
  created_at: string;
  candidate_name: string;
  job: Job;
  source_skills: string[];
  missing_skills: string[];
  changes: ResumeChange[];
  reviewed: number;
  export_ready: boolean;
  limitation: string;
};
export type Explanation = {
  memory_evidence?: {
    reference: string;
    job_reference: string;
    claim: string;
    source_text: string;
  }[];
  memory_adjustments?: { avoidance_ids: string[]; deduction_points: number };
  summary: string;
  evidence: { reference: string; job_reference: string; claim: string }[];
  constraint_evidence: {
    preference_id?: string;
    category: string;
    actual: unknown;
    satisfied: boolean;
  }[];
  missing_qualifications: string[];
  uncertainties: string[];
  score_label: string;
  search_context_adjustments?: {
    scope: string;
    matched_negative_terms: string[];
    deduction_points: number;
    job_references: string[];
    method: string;
  };
};
export type Match = {
  job: Job;
  score: number;
  rank: number;
  dimensions: Record<string, number>;
  explanation: Explanation;
  match_result_id?: string;
};
export type Matches = {
  corpus_size?: number;
  search_context?: {
    work_locations: string[];
    exclusions: { term: string; constraint_type: "hard" | "soft" }[];
  };
  results: Match[];
  eligible_count: number;
  excluded: { job: Job; reasons: string[] }[];
  needs_verification: { job: Job; reasons: string[] }[];
  revision: number;
  retrieval_ms: number;
  ranking_ms: number;
  retrieval_backend: string;
};
export type Preview = {
  id: string;
  summary: Record<string, number>;
  before: Matches;
  after: Matches;
  current_preferences: Preference[];
  current_items: CareerItem[];
  proposed_items: CareerItem[];
  proposed_preferences: Preference[];
  corpus_hash: string;
  changes: {
    job: Job;
    before_rank: number | null;
    after_rank: number | null;
    before_score: number | null;
    after_score: number | null;
    kind: string;
    reason: string;
  }[];
};
export type AppRecord = {
  id: string;
  job_id: string;
  job: Job;
  status: string;
  version: number;
  archived: boolean;
  details: { follow_up?: string; deadline?: string; resume_version?: string };
  original_match: {
    explanation?: Explanation;
    score?: number;
    revision?: number;
    preferences?: Preference[];
    privacy_redacted?: boolean;
  };
  created_at: string;
};
export type AppEvent = {
  id: string;
  previous_status: string | null;
  new_status: string;
  event_type: string;
  version: number;
  created_at: string;
  reason?: string;
  source: string;
};
export type AppDetail = AppRecord & {
  events: AppEvent[];
  notes: { id: string; text: string; kind: string; created_at: string }[];
  current_assessment: Matches & { message?: string };
};

export type InterviewMeeting = {
  id: string;
  application_id: string;
  previous_meeting_id: string | null;
  originating_request_id: string | null;
  starts_at: string;
  ends_at: string;
  status: "scheduled" | "completed" | "cancelled" | "no_show";
  source: string;
  version: number;
  created_at: string;
  outcome_confirmation_required: boolean;
};
export type FollowUpRequest = {
  id: string;
  application_id: string;
  previous_meeting_id: string;
  accepted_meeting_id: string | null;
  proposed_start_at: string;
  duration_minutes: number;
  message: string;
  status: "pending" | "accepted" | "declined" | "cancelled";
  response_reason: string | null;
  version: number;
  created_at: string;
  simulation: true;
  delivery: {
    id: string;
    status: "queued" | "delivered" | "failed" | "cancelled";
    channel: string;
    attempts: number;
    version: number;
    last_error_code: string | null;
    delivered_at: string | null;
  };
};
export type FollowUpState = {
  application_version: number;
  eligibility: {
    eligible: boolean;
    code: string;
    message: string;
    previous_meeting_id?: string;
    meeting_id?: string;
    request_id?: string;
  };
  meetings: InterviewMeeting[];
  requests: FollowUpRequest[];
  next_cursor: string | null;
  events: {
    id: string;
    event_type: string;
    actor: string;
    previous_status: string | null;
    new_status: string;
    created_at: string;
  }[];
};
export type Suggestion = {
  id: string;
  status: string;
  proposal: Change;
  evidence: {
    id: string;
    application_id: string;
    reason: string;
    actor: string;
    created_at: string;
  }[];
};
export type Demo = {
  revision: number;
  corpus_size: number;
  demo_mode: boolean;
  extraction_mode: string;
  implicit_ranking: boolean;
  profile: {
    name: string;
    skills: string[];
    summary: string;
    years_experience: number;
  };
};
export type Insights = {
  total_applications: number;
  applied_count: number;
  interview_count: number;
  offer_count: number;
  interview_conversion: number | null;
  offer_conversion: number | null;
  denominator: string;
  status_distribution: Record<string, number>;
  applications_over_time: Record<string, number>;
  average_response_days: number | null;
  response_sample_size: number;
  candidate_rejection_reasons: Record<string, number>;
  confirmed_preference_changes: number;
  recommendations_saved: number;
  recommendations_not_saved: number;
  recommendations_denominator: number;
  limitation: string;
};
export type Evaluation = {
  follow_ups?: {
    fixture_version: string;
    probes: Record<string, boolean>;
    passed: number;
    cases: number;
    duration_ms: number;
    limitation: string;
  };
  memory_v3?: {
    catalog_size: number;
    extraction: {
      cases: number;
      precision: number;
      recall: number;
      exact_case_accuracy: number;
    };
    recall: {
      cases: number;
      recall_at_5: number;
      citation_support: number;
      mean_retrieval_ms: number;
      unknown_query_empty: boolean;
    };
    expanded_matching: {
      corpus_size: number;
      query_count: number;
      results: {
        query: string;
        precision_at_5: number;
        recall_at_10: number;
        ndcg_at_10: number;
      }[];
    };
  };
  id: string;
  created_at: string;
  corpus_size: number;
  query_count: number;
  qrels_count: number;
  extraction: {
    precision: number;
    recall: number;
    cases: number;
    unit: string;
  };
  systems: {
    name: string;
    precision_at_5: number;
    recall_at_10: number;
    ndcg_at_10: number;
    hard_constraint_violation_rate: number;
    explanation_evidence_support: number;
    ranking_ms: number;
  }[];
  reliability_probes: Record<string, boolean>;
  probe_success_rate: number;
  retrieval_ms: number;
  end_to_end_ms: number;
  limitations: string[];
};
