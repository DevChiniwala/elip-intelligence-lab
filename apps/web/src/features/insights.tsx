"use client";
import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Info, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import type { Change, Insights, Suggestion } from "@/lib/types";
import { date, label, percent } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/dialog";
import { useNotice } from "@/components/providers";
import { Empty, Loading, ErrorState, Kicker, Tag, Stat } from "./common";
import { stages } from "./constants";
import { PreferenceEditor } from "./memory";

export function Suggestions({
  onPreview,
}: {
  onPreview: (c: Change[], id?: string) => void;
}) {
  const query = useQuery({
    queryKey: ["suggestions"],
    queryFn: () => api<{ suggestions: Suggestion[] }>("/feedback/suggestions"),
  });
  const [editing, setEditing] = useState<Suggestion | null>(null),
    client = useQueryClient(),
    notice = useNotice();
  const dismiss = useMutation({
    mutationFn: ({ id, suppress }: { id: string; suppress: boolean }) =>
      api(`/feedback/suggestions/${id}/dismiss`, "POST", {
        do_not_suggest: suppress,
      }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["suggestions"] });
      notice("Suggestion dismissed. Career memory is unchanged.");
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const pending =
    query.data?.suggestions.filter((s) => s.status === "pending") ?? [];
  return (
    <section className="panel suggestions">
      <div className="section-heading">
        <div>
          <h2>A pattern worth considering</h2>
          <p>Feedback becomes memory only when you confirm it.</p>
        </div>
        <Sparkles size={18} />
      </div>
      {query.isPending ? (
        <Loading />
      ) : query.error ? (
        <ErrorState error={query.error} retry={() => query.refetch()} />
      ) : !pending.length ? (
        <Empty
          title="No suggestions to review"
          text="Three distinct candidate declines for too much frontend work will produce an inspectable, soft-preference suggestion."
        />
      ) : (
        pending.map((s) => (
          <div className="suggestion" key={s.id}>
            <Tag>Based on {s.evidence.length} candidate outcomes</Tag>
            <h3>More infrastructure. Less frontend?</h3>
            <p>
              You’ve declined several frontend-focused roles. Would you like to
              prioritize backend and AI infrastructure responsibilities?
            </p>
            <details>
              <summary>Supporting feedback events</summary>
              {s.evidence.map((e) => (
                <Link
                  href="/applications"
                  className="feedback-evidence"
                  key={e.id}
                >
                  <span>
                    {label(e.reason)} · {e.actor}
                  </span>
                  <code>{e.id.slice(0, 12)}</code>
                </Link>
              ))}
            </details>
            <div className="suggestion-actions">
              <Button size="sm" onClick={() => onPreview([s.proposal], s.id)}>
                Preview & confirm <ArrowRight size={14} />
              </Button>
              <Button size="sm" variant="outline" onClick={() => setEditing(s)}>
                Edit
              </Button>
              <Button
                size="sm"
                variant="ghost"
                onClick={() => dismiss.mutate({ id: s.id, suppress: false })}
                disabled={dismiss.isPending}
              >
                Ignore
              </Button>
              <button
                className="quiet text-button"
                onClick={() => dismiss.mutate({ id: s.id, suppress: true })}
                disabled={dismiss.isPending}
              >
                Don’t suggest again
              </button>
            </div>
          </div>
        ))
      )}
      <Modal
        open={!!editing}
        onClose={() => setEditing(null)}
        title="Edit your suggested preference"
        description="Feedback updates stay soft and use the same match impact preview."
      >
        {editing && (
          <PreferenceEditor
            allowHard={false}
            preference={editing.proposal}
            onSave={(change) => {
              onPreview([{ ...change, constraint_type: "soft" }], editing.id);
              setEditing(null);
            }}
          />
        )}
      </Modal>
    </section>
  );
}

export function InsightsPage({
  onPreview,
}: {
  onPreview: (c: Change[], id?: string) => void;
}) {
  const query = useQuery({
    queryKey: ["insights"],
    queryFn: () => api<Insights>("/insights"),
  });
  if (query.isPending) return <Loading />;
  if (query.error)
    return <ErrorState error={query.error} retry={() => query.refetch()} />;
  const d = query.data!;
  return (
    <>
      <div className="page-header compact">
        <div>
          <Kicker>OUTCOMES BECOME UNDERSTANDING</Kicker>
          <h1>A clearer view of your search.</h1>
          <p>
            Calculated from stored application events. No assumptions about your
            employability.
          </p>
        </div>
        <Tag>Synthetic event data</Tag>
      </div>
      <div className="stat-grid">
        <Stat
          title="Tracked opportunities"
          value={d.total_applications}
          note={`${d.applied_count} recorded as applied`}
        />
        <Stat
          title="Interview conversion"
          value={percent(d.interview_conversion)}
          note={`${d.interview_count} / ${d.applied_count} applied opportunities`}
        />
        <Stat
          title="Offer conversion"
          value={percent(d.offer_conversion)}
          note={`${d.offer_count} / ${d.applied_count} applied opportunities`}
        />
        <Stat
          title="Average time to response"
          value={
            d.average_response_days == null
              ? "—"
              : `${d.average_response_days.toFixed(1)}d`
          }
          note={`${d.response_sample_size} recorded responses`}
        />
      </div>
      <p className="denominator">
        <Info size={14} />
        {d.denominator}
      </p>
      <div className="two-column">
        <section className="panel">
          <div className="section-heading">
            <h2>Your pipeline</h2>
            <Tag>{d.total_applications} total</Tag>
          </div>
          <div className="bar-chart">
            {stages.map((s) => (
              <div key={s}>
                <span>
                  <i className={`stage-dot stage-${s}`} />
                  {label(s)}
                </span>
                <div className="bar-track">
                  <div
                    style={{
                      width: `${((d.status_distribution[s] ?? 0) / Math.max(1, d.total_applications)) * 100}%`,
                    }}
                  />
                </div>
                <strong>{d.status_distribution[s] ?? 0}</strong>
              </div>
            ))}
          </div>
        </section>
        <section className="panel">
          <div className="section-heading">
            <h2>What didn’t fit</h2>
            <span className="quiet">Candidate reasons only</span>
          </div>
          {Object.entries(d.candidate_rejection_reasons).length ? (
            Object.entries(d.candidate_rejection_reasons).map(([r, n]) => (
              <div className="reason-row" key={r}>
                <span>{label(r)}</span>
                <strong>{n}</strong>
              </div>
            ))
          ) : (
            <Empty
              title="No reasons recorded"
              text="Optional outcome feedback helps you inspect patterns over time."
            />
          )}
          <div className="insight-mini">
            <strong>{d.confirmed_preference_changes}</strong>
            <span>confirmed preference changes from feedback</span>
          </div>
        </section>
      </div>
      <Suggestions onPreview={onPreview} />
      <div className="two-column">
        <section className="panel">
          <h2>Applications over time</h2>
          {Object.keys(d.applications_over_time).length ? (
            Object.entries(d.applications_over_time).map(([day, n]) => (
              <div className="reason-row" key={day}>
                <span>{date(day)}</span>
                <strong>{n} application events</strong>
              </div>
            ))
          ) : (
            <p className="muted">No recorded Applied transitions yet.</p>
          )}
        </section>
        <section className="panel">
          <h2>From recommendation to saved</h2>
          <div className="acceptance-stat">
            <strong>{d.recommendations_saved}</strong>
            <span>
              saved of {d.recommendations_denominator} distinct recommended jobs
            </span>
          </div>
          <p className="fine-print">
            {d.recommendations_not_saved} not saved. This does not imply they
            were seen or ignored.
          </p>
        </section>
      </div>
      <div className="quiet-callout">
        <Info size={18} />
        <p>{d.limitation}</p>
      </div>
    </>
  );
}
