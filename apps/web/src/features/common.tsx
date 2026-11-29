"use client";
import { Check, Info, MapPin, ShieldCheck, Sparkles } from "lucide-react";
import type { Explanation, Job } from "@/lib/types";
import { label } from "@/lib/utils";
import { Button } from "@/components/ui/button";

export function Empty({ title, text }: { title: string; text: string }) {
  return (
    <div className="empty">
      <span className="empty-symbol">
        <LayersIcon />
      </span>
      <h3>{title}</h3>
      <p>{text}</p>
    </div>
  );
}

export function LayersIcon() {
  return <Sparkles size={21} />;
}

export function Loading() {
  return (
    <div
      role="status"
      aria-label="Loading workspace"
      className="skeleton-stack"
    >
      <div className="skeleton" />
      <div className="skeleton" />
      <div className="skeleton" />
    </div>
  );
}

export function ErrorState({
  error,
  retry,
}: {
  error: Error;
  retry: () => void;
}) {
  return (
    <div className="error-state" role="alert">
      <Info size={20} />
      <div>
        <h3>We couldn’t load this view</h3>
        <p>{error.message}</p>
      </div>
      <Button variant="outline" onClick={retry}>
        Try again
      </Button>
    </div>
  );
}

export function Kicker({ children }: { children: React.ReactNode }) {
  return (
    <div className="kicker">
      <span />
      {children}
    </div>
  );
}

export function Tag({
  children,
  hard = false,
}: {
  children: React.ReactNode;
  hard?: boolean;
}) {
  return (
    <span className={hard ? "tag tag-hard" : "tag"}>
      {hard && <ShieldCheck size={11} />} {children}
    </span>
  );
}

export function Salary({ job }: { job: Job }) {
  return (
    <>
      {job.salary_min == null
        ? "Salary not published"
        : job.salary_min === 0
          ? "Unpaid"
          : `₹${(job.salary_min / 100000).toFixed(0)}–${((job.salary_max ?? job.salary_min) / 100000).toFixed(0)}L / year`}
    </>
  );
}

export function JobMeta({ job }: { job: Job }) {
  return (
    <div className="job-meta">
      <span>
        <MapPin size={13} />
        {job.work_mode === "remote"
          ? "Remote"
          : job.location
            ? label(job.location)
            : "Location unknown"}
      </span>
      <span>
        <Salary job={job} />
      </span>
      <span>{label(job.company_stage ?? "unknown")}</span>
    </div>
  );
}

export function JobFacts({ job }: { job: Job }) {
  const fields = [
    ["Location", job.location ? label(job.location) : "Unknown", "location"],
    [
      "Work mode",
      job.work_mode ? label(job.work_mode) : "Unknown",
      "work_mode",
    ],
    ["Employment", label(job.employment_type), "employment_type"],
    [
      "Authorization",
      job.work_authorization ? label(job.work_authorization) : "Unknown",
      "work_authorization",
    ],
    ["Posting date", job.posted_date ?? "Unknown", "posted_date"],
    [
      "Listing state",
      job.expired ? "Expired" : "Not marked expired in this synthetic dataset",
      "expired",
    ],
  ];
  return (
    <section className="job-facts" aria-label="Normalized job facts">
      <h3>The evidence behind the card</h3>
      <p>
        These are the same normalized fields used by matching. Unknown values
        are not verified requirements.
      </p>
      <dl>
        {fields.map(([name, value, field]) => (
          <div key={field}>
            <dt>{name}</dt>
            <dd>
              {value}
              <code>
                job:{job.id}:{field}
              </code>
            </dd>
          </div>
        ))}
      </dl>
      <small>
        Source: {job.source?.reference ?? "Manual opportunity"} · Synthetic
        data, not a live employer opening
      </small>
    </section>
  );
}

export function Stat({
  title,
  value,
  note,
}: {
  title: string;
  value: React.ReactNode;
  note: string;
}) {
  return (
    <div className="stat">
      <span>{title}</span>
      <strong>{value}</strong>
      <small>{note}</small>
    </div>
  );
}

export function CompanyMark({ name }: { name: string }) {
  return (
    <span className={`company-mark tone-${name.charCodeAt(0) % 4}`}>
      {name[0]}
    </span>
  );
}

export function Evidence({ explanation }: { explanation?: Explanation }) {
  if (!explanation?.evidence)
    return (
      <p className="muted">
        No retained normalized explanation. A privacy deletion may have removed
        the original snapshot.
      </p>
    );
  return (
    <div className="evidence">
      <p>{explanation.summary}</p>
      <h3>Supporting evidence</h3>
      {explanation.evidence.map((e, i) => (
        <div className="evidence-row" key={i}>
          <Check size={14} />
          <div>
            <strong>{e.claim}</strong>
            <code>
              {e.reference} → {e.job_reference}
            </code>
          </div>
        </div>
      ))}
      <h3>Hard constraint decisions</h3>
      {!!explanation.memory_evidence?.length && (
        <section>
          <h3>Career memory sources</h3>
          {explanation.memory_evidence.map((item, i) => (
            <div className="evidence-row" key={i}>
              <div>
                <strong>{item.claim}</strong>
                <blockquote>{item.source_text}</blockquote>
                <code>
                  {item.reference} → {item.job_reference}
                </code>
              </div>
            </div>
          ))}
        </section>
      )}
      {!!explanation.memory_adjustments?.deduction_points && (
        <p>
          Confirmed avoidances reduced compatibility by{" "}
          {explanation.memory_adjustments.deduction_points} points. Sources:{" "}
          {explanation.memory_adjustments.avoidance_ids.join(", ")}
        </p>
      )}
      {explanation.constraint_evidence.map((e, i) => (
        <p key={i}>
          {e.satisfied ? "✓" : "?"} {label(e.category)}
          {e.preference_id?.startsWith("search-context:")
            ? " (this search only)"
            : ""}{" "}
          · <code>{JSON.stringify(e.actual)}</code>
        </p>
      ))}
      {!!explanation.search_context_adjustments?.matched_negative_terms
        .length && (
        <p>
          This search only:{" "}
          {explanation.search_context_adjustments.matched_negative_terms.join(
            ", ",
          )}{" "}
          reduced compatibility by{" "}
          {explanation.search_context_adjustments.deduction_points} points.{" "}
          <code>
            {explanation.search_context_adjustments.job_references.join(", ")}
          </code>
        </p>
      )}
      <h3>Qualifications to check</h3>
      <p>
        {explanation.missing_qualifications.length
          ? explanation.missing_qualifications.join(", ")
          : "No missing required skills in this fixture. Other qualifications may still apply."}
      </p>
      <h3>Uncertainties</h3>
      {explanation.uncertainties.length ? (
        <ul>
          {explanation.uncertainties.map((u) => (
            <li key={u}>{u}</li>
          ))}
        </ul>
      ) : (
        <p>
          No missing normalized fields identified. Verify all details with the
          employer.
        </p>
      )}
      <small>{explanation.score_label}</small>
    </div>
  );
}
