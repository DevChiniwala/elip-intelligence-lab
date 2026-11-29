"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  Download,
  FileCheck2,
  History,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { api } from "@/lib/api";
import type {
  Job,
  ResumeChange,
  ResumeReview,
  ResumeSummary,
} from "@/lib/types";
import { date } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { useNotice } from "@/components/providers";
import { Empty, ErrorState, Kicker, Loading, Tag } from "./common";

export function ResumeStudio() {
  const notice = useNotice(),
    client = useQueryClient();
  const [jobId, setJobId] = useState("syn-030");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const jobs = useQuery({
    queryKey: ["resume-jobs"],
    queryFn: () => api<{ jobs: Job[] }>("/jobs"),
  });
  const reviews = useQuery({
    queryKey: ["resume-reviews"],
    queryFn: () => api<{ reviews: ResumeSummary[] }>("/resume/reviews"),
  });
  const reviewId = selectedId ?? reviews.data?.reviews[0]?.id;
  const review = useQuery({
    queryKey: ["resume-review", reviewId],
    queryFn: () => api<ResumeReview>(`/resume/reviews/${reviewId}`),
    enabled: !!reviewId,
  });
  const create = useMutation({
    mutationFn: () =>
      api<ResumeReview>("/resume/reviews", "POST", { job_id: jobId }),
    onSuccess: (result) => {
      setSelectedId(result.id);
      client.setQueryData(["resume-review", result.id], result);
      client.invalidateQueries({ queryKey: ["resume-reviews"] });
    },
    onError: (error: Error) => notice(error.message, true),
  });
  const decide = useMutation({
    mutationFn: ({
      changeId,
      decision,
    }: {
      changeId: ResumeChange["id"];
      decision: "apply" | "keep";
    }) =>
      api<ResumeReview>(`/resume/reviews/${reviewId}/decision`, "PATCH", {
        change_id: changeId,
        decision,
        expected_version: review.data!.version,
      }),
    onSuccess: (result) => {
      client.setQueryData(["resume-review", result.id], result);
      client.invalidateQueries({ queryKey: ["resume-reviews"] });
    },
    onError: (error: Error) => {
      notice(error.message, true);
      review.refetch();
    },
  });
  const download = useMutation({
    mutationFn: () =>
      api<{ filename: string; content: string; content_type: string }>(
        `/resume/reviews/${reviewId}/export`,
      ),
    onSuccess: (result) => {
      const url = URL.createObjectURL(
        new Blob([result.content], { type: result.content_type }),
      );
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = result.filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 5000);
      notice("Reviewed synthetic Markdown prepared for download.");
    },
    onError: (error: Error) => notice(error.message, true),
  });
  const data = review.data;
  return (
    <>
      <div className="page-header compact">
        <div>
          <Kicker>BETTER WORDS. THE SAME FACTS.</Kicker>
          <h1>Your story, with your say.</h1>
          <p>Review every proposed change. Keep the evidence intact.</p>
        </div>
        <Tag>Synthetic resume lab</Tag>
      </div>
      <div className="resume-setup panel">
        <div>
          <FileCheck2 size={20} />
          <div>
            <h2>Review for an opportunity</h2>
            <p>
              Deterministic editing of synthetic facts. No resume upload or paid
              model required.
            </p>
          </div>
        </div>
        {jobs.error ? (
          <ErrorState error={jobs.error} retry={() => jobs.refetch()} />
        ) : (
          <div className="resume-create-row">
            <label htmlFor="resume-job">Target opportunity</label>
            <select
              id="resume-job"
              value={jobId}
              disabled={jobs.isPending || create.isPending}
              onChange={(event) => setJobId(event.target.value)}
            >
              {jobs.data?.jobs
                .filter((job) => !job.expired)
                .map((job) => (
                  <option key={job.id} value={job.id}>
                    {job.title} · {job.company}
                  </option>
                ))}
            </select>
            <Button
              onClick={() => create.mutate()}
              disabled={!jobs.data || create.isPending}
            >
              {create.isPending ? "Preparing review…" : "Create review"}
              <Sparkles size={14} />
            </Button>
          </div>
        )}
      </div>
      {reviews.error ? (
        <ErrorState error={reviews.error} retry={() => reviews.refetch()} />
      ) : null}
      {!!reviews.data?.reviews.length && (
        <div className="resume-history">
          <History size={15} />
          <label htmlFor="resume-history">Recent reviews</label>
          <select
            id="resume-history"
            value={reviewId}
            onChange={(event) => setSelectedId(event.target.value)}
          >
            {reviews.data.reviews.map((item) => (
              <option key={item.id} value={item.id}>
                {item.job.title} · {item.job.company} · {item.reviewed}/
                {item.change_count} reviewed · {date(item.created_at)}
              </option>
            ))}
          </select>
        </div>
      )}
      {reviewId && review.isPending ? (
        <Loading />
      ) : review.error ? (
        <ErrorState error={review.error} retry={() => review.refetch()} />
      ) : !data ? (
        <Empty
          title="A thoughtful edit starts with a source"
          text="Choose a synthetic opportunity to compare your original statements with proposed edits. Nothing changes automatically."
        />
      ) : (
        <>
          <div className="resume-review-header">
            <div>
              <h2>{data.job.title}</h2>
              <p>
                {data.job.company} · Synthetic · Review v{data.version}
              </p>
            </div>
            <div>
              <strong>
                {data.reviewed} / {data.changes.length} reviewed
              </strong>
              <progress
                aria-label="Resume review progress"
                value={data.reviewed}
                max={data.changes.length}
              />
            </div>
          </div>
          <div className="resume-layout">
            <div className="resume-changes">
              {data.changes.map((change) => (
                <article
                  className={`resume-change ${change.decision !== "pending" ? "decided" : ""}`}
                  key={change.id}
                >
                  <div className="row-between">
                    <h3>{change.label}</h3>
                    <Tag>
                      {change.decision === "apply"
                        ? "Applied"
                        : change.decision === "keep"
                          ? "Kept original"
                          : "Needs your decision"}
                    </Tag>
                  </div>
                  <div className="resume-comparison">
                    <div>
                      <span className="eyebrow">YOUR SOURCE</span>
                      <p>{change.original}</p>
                    </div>
                    <div>
                      <span className="eyebrow">PROPOSED</span>
                      <p>{change.suggested}</p>
                    </div>
                  </div>
                  <div className="resume-guard">
                    <ShieldCheck size={15} />
                    <p>
                      {change.reason}
                      <small>
                        {change.guard.passed
                          ? "Supplied-fact guard passed"
                          : "Unsupported change: applying is blocked"}{" "}
                        · {change.source_reference}
                      </small>
                    </p>
                  </div>
                  <div className="resume-decision-actions">
                    <Button
                      variant="outline"
                      size="sm"
                      aria-label={`Keep original ${change.id}`}
                      disabled={decide.isPending || change.decision === "keep"}
                      onClick={() =>
                        decide.mutate({ changeId: change.id, decision: "keep" })
                      }
                    >
                      {change.decision === "keep" && <Check size={13} />}Keep
                      mine
                    </Button>
                    <Button
                      size="sm"
                      aria-label={`Apply suggested ${change.id}`}
                      disabled={
                        decide.isPending ||
                        change.decision === "apply" ||
                        !change.guard.passed
                      }
                      onClick={() =>
                        decide.mutate({
                          changeId: change.id,
                          decision: "apply",
                        })
                      }
                    >
                      {change.decision === "apply" && <Check size={13} />}Apply
                      change
                    </Button>
                  </div>
                </article>
              ))}
            </div>
            <aside className="resume-context">
              <section className="panel">
                <ShieldCheck size={20} />
                <h3>Polish without overclaiming.</h3>
                <p>
                  Numbers alone are not enough. The benchmark edit retains its
                  metric, unit, scope and qualifier.
                </p>
                <h4>Requirements not in the source</h4>
                <p>
                  {data.missing_skills.length
                    ? data.missing_skills.join(", ")
                    : "No missing skills in this synthetic comparison."}
                </p>
                <small>
                  Missing requirements are shown for review and never added as
                  candidate qualifications.
                </small>
              </section>
              <section className="panel">
                <h3>What the lab can verify</h3>
                <p>{data.limitation}</p>
                <small>
                  No employer submission. Every decision is saved; reopening
                  keeps your progress.
                </small>
              </section>
            </aside>
          </div>
          <section className="reviewed-document panel">
            <div className="section-heading">
              <div>
                <h2>Your reviewed document</h2>
                <p>
                  Applied edits use proposed text. Kept or pending edits retain
                  the source.
                </p>
              </div>
              <Button
                variant="outline"
                disabled={!data.export_ready || download.isPending}
                onClick={() => download.mutate()}
              >
                <Download size={15} />
                Download reviewed Markdown
              </Button>
            </div>
            {!data.export_ready && (
              <p className="review-export-hint">
                Decide on all {data.changes.length} changes to enable export.
              </p>
            )}
            <div className="resume-document">
              <strong>{data.candidate_name} · Synthetic resume</strong>
              {data.changes.map((change) => (
                <div key={change.id}>
                  <h4>{change.id}</h4>
                  <p>
                    {change.decision === "apply"
                      ? change.suggested
                      : change.original}
                  </p>
                </div>
              ))}
            </div>
          </section>
        </>
      )}
    </>
  );
}
