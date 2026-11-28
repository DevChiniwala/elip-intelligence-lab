"use client";
import { ArrowRight, Check, ShieldCheck } from "lucide-react";
import type { Preview } from "@/lib/types";
import { label } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Tag } from "./common";

export function PreviewPanel({
  preview,
  commit,
  cancel,
  pending,
}: {
  preview: Preview;
  commit: () => void;
  cancel: () => void;
  pending: boolean;
}) {
  const changes = preview.changes.filter((c) => c.kind !== "unchanged");
  return (
    <div className="preview-panel">
      <div className="preview-stats">
        {[
          { key: "newly_eligible", title: "Newly eligible" },
          { key: "excluded", title: "Become excluded" },
          { key: "reranked", title: "Ranking changes" },
          { key: "unchanged", title: "Unchanged" },
        ].map(({ key, title }) => (
          <div key={key}>
            <strong>{preview.summary[key]}</strong>
            <span>{title}</span>
          </div>
        ))}
      </div>
      <div className="preview-preferences">
        <span>PROPOSED MEMORY</span>
        {preview.proposed_preferences
          .filter(
            (p) =>
              !preview.current_preferences.some(
                (c) =>
                  c.category === p.category &&
                  JSON.stringify(c.value) === JSON.stringify(p.value) &&
                  c.constraint_type === p.constraint_type,
              ),
          )
          .map((p) => (
            <div key={p.category}>
              <strong>{label(p.category)}</strong>
              <span>
                {preview.current_preferences
                  .find((c) => c.category === p.category)
                  ?.value.join(" + ") ?? "Not set"}
              </span>
              <ArrowRight size={14} />
              <b>{p.value.join(" + ")}</b>
              <Tag hard={p.constraint_type === "hard"}>{p.constraint_type}</Tag>
            </div>
          ))}
      </div>
      <div className="ranking-comparison">
        {[
          { title: "Current recommendations", result: preview.before },
          { title: "With your proposed preference", result: preview.after },
        ].map(({ title, result }) => (
          <div key={title}>
            <div className="comparison-title">
              <h3>{title}</h3>
              <small>{result.eligible_count} eligible</small>
            </div>
            {result.results.slice(0, 6).map((m) => (
              <div className="ranking-row" key={m.job.id}>
                <span className="rank-number">{m.rank}</span>
                <div>
                  <strong>{m.job.title}</strong>
                  <small>
                    {m.job.company} ·{" "}
                    {m.job.work_mode === "remote"
                      ? "Remote"
                      : label(m.job.location ?? "unknown")}
                  </small>
                </div>
                <b>{m.score}</b>
              </div>
            ))}
            {!result.results.length && (
              <p className="muted">No verified eligible jobs.</p>
            )}
          </div>
        ))}
      </div>
      <details className="delta-details" open>
        <summary>
          What changed & why <span>{changes.length} opportunities</span>
        </summary>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Opportunity</th>
                <th>Change</th>
                <th>Rank</th>
                <th>Score</th>
              </tr>
            </thead>
            <tbody>
              {changes.slice(0, 20).map((c) => (
                <tr key={c.job.id}>
                  <td>
                    <strong>{c.job.title}</strong>
                    <small>{c.job.company}</small>
                    <small>{c.reason}</small>
                  </td>
                  <td>
                    <Tag>{label(c.kind)}</Tag>
                  </td>
                  <td>
                    {c.before_rank ?? "—"} → {c.after_rank ?? "—"}
                  </td>
                  <td>
                    {c.before_score ?? "—"} → {c.after_score ?? "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {changes.length > 20 && (
          <p className="quiet">
            Showing 20 of {changes.length} changes; both rankings use the
            complete corpus.
          </p>
        )}
      </details>
      <div className="snapshot-note">
        <ShieldCheck size={14} />
        <span>
          One corpus snapshot · Feature-hash v1 · Same weights ·{" "}
          {preview.corpus_hash.slice(0, 12)}
          <br />
          Compatibility is a heuristic, not a probability of getting hired.
        </span>
      </div>
      <div className="dialog-actions sticky-actions">
        <Button variant="outline" onClick={cancel} disabled={pending}>
          Cancel preview
        </Button>
        <Button onClick={commit} disabled={pending}>
          {pending ? "Saving…" : "Confirm preference update"}
          <Check size={15} />
        </Button>
      </div>
    </div>
  );
}
