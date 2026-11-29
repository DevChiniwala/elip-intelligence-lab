"use client";
import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  ArrowUpRight,
  Check,
  Plus,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { api } from "@/lib/api";
import type {
  AppRecord,
  Change,
  Match,
  Matches,
  Preference,
} from "@/lib/types";
import { date, label, percent } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/dialog";
import { useNotice } from "@/components/providers";
import {
  Empty,
  LayersIcon,
  Loading,
  ErrorState,
  Kicker,
  Tag,
  JobMeta,
  JobFacts,
  CompanyMark,
  Evidence,
} from "./common";

export function MatchPage({
  prefs,
  onPreview,
}: {
  prefs: Preference[];
  onPreview: (c: Change[]) => void;
}) {
  const emptyContext = {
    work_locations: [] as string[],
    exclusions: [] as { term: string; constraint_type: "hard" | "soft" }[],
  };
  const [query, setQuery] = useState(""),
    [submitted, setSubmitted] = useState(""),
    [location, setLocation] = useState(""),
    [avoid, setAvoid] = useState(""),
    [avoidType, setAvoidType] = useState<"hard" | "soft">("soft"),
    [context, setContext] = useState(emptyContext),
    [selected, setSelected] = useState<Match | null>(null),
    [tab, setTab] = useState("eligible");
  const matches = useQuery({
    queryKey: ["matches", submitted, context],
    queryFn: () =>
      api<Matches>("/matches/search", "POST", {
        query: submitted || "Applied AI agent infrastructure python",
        limit: 60,
        context,
      }),
  });
  const apps = useQuery({
    queryKey: ["applications"],
    queryFn: () => api<{ applications: AppRecord[] }>("/applications"),
  });
  const notice = useNotice(),
    client = useQueryClient();
  const save = useMutation({
    mutationFn: (m: Match) =>
      api("/applications", "POST", {
        job_id: m.job.id,
        match_result_id: m.match_result_id,
      }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["applications"] });
      client.invalidateQueries({ queryKey: ["insights"] });
      notice("Opportunity saved to your application tracker.");
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const saved = new Set(apps.data?.applications.map((a) => a.job_id));
  return (
    <>
      <div className="page-header compact">
        <div>
          <Kicker>OPPORTUNITIES, WITH CONTEXT</Kicker>
          <h1>Good fits. Better context.</h1>
          <p>Grounded in your experience. Filtered by your non-negotiables.</p>
        </div>
        <Tag>Synthetic corpus · {matches.data?.corpus_size ?? "…"} jobs</Tag>
      </div>
      <div className="match-layout">
        <div>
          <form
            className="search-bar"
            onSubmit={(e) => {
              e.preventDefault();
              setSubmitted(query);
              setContext({
                work_locations: location ? [location] : [],
                exclusions: avoid.trim()
                  ? [{ term: avoid.trim(), constraint_type: avoidType }]
                  : [],
              });
            }}
          >
            <Search size={18} />
            <label className="sr-only" htmlFor="job-search">
              Search job interests
            </label>
            <input
              id="job-search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search by role, skill or responsibility…"
            />
            <Button variant="outline" size="sm" type="submit">
              Search
            </Button>
          </form>
          <fieldset className="search-context-controls">
            <legend>This search only</legend>
            <p>
              Temporary filters narrow your saved hard constraints. Career
              memory stays unchanged.
            </p>
            <div className="context-fields">
              <label>
                Location
                <select
                  aria-label="Temporary search location"
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                >
                  <option value="">Use career memory</option>
                  <option value="remote">Remote</option>
                  <option value="bengaluru">Bengaluru</option>
                  <option value="gurugram">Gurugram</option>
                </select>
              </label>
              <label>
                Avoid a keyword
                <input
                  aria-label="Temporary negative keyword"
                  value={avoid}
                  onChange={(e) => setAvoid(e.target.value)}
                  placeholder="e.g. frontend"
                  maxLength={80}
                />
              </label>
              <label>
                Strength
                <select
                  aria-label="Negative preference strength"
                  value={avoidType}
                  onChange={(e) =>
                    setAvoidType(e.target.value as "hard" | "soft")
                  }
                >
                  <option value="soft">Prefer less</option>
                  <option value="hard">Exclude</option>
                </select>
              </label>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setLocation("");
                  setAvoid("");
                  setContext(emptyContext);
                }}
              >
                Clear context
              </Button>
            </div>
            <small>
              Choose filters, then Search. Keyword matching is a transparent
              lexical heuristic.
            </small>
            {!!(
              matches.data?.search_context?.work_locations.length ||
              matches.data?.search_context?.exclusions.length
            ) && (
              <p role="status">
                Applied to these results only:{" "}
                {[
                  ...matches.data!.search_context!.work_locations,
                  ...matches.data!.search_context!.exclusions.map(
                    (item) =>
                      `${item.constraint_type === "hard" ? "exclude" : "prefer less"} ${item.term}`,
                  ),
                ].join("; ")}
                . Saved preferences are unchanged.
              </p>
            )}
          </fieldset>
          <div className="tabs" role="tablist" aria-label="Match eligibility">
            {[
              {
                id: "eligible",
                name: "Eligible",
                count: matches.data?.eligible_count,
              },
              {
                id: "verification",
                name: "Needs verification",
                count: matches.data?.needs_verification.length,
              },
              {
                id: "excluded",
                name: "Excluded",
                count: matches.data?.excluded.length,
              },
            ].map((t) => (
              <button
                role="tab"
                aria-selected={tab === t.id}
                className={tab === t.id ? "selected" : ""}
                key={t.id}
                onClick={() => setTab(t.id)}
              >
                {t.name}
                <span>{t.count ?? "—"}</span>
              </button>
            ))}
          </div>
          {matches.isPending ? (
            <Loading />
          ) : matches.error ? (
            <ErrorState error={matches.error} retry={() => matches.refetch()} />
          ) : (
            <>
              {tab === "eligible" ? (
                <div className="match-list">
                  {matches.data?.results.map((m) => (
                    <article className="match-card" key={m.job.id}>
                      <div className="match-card-top">
                        <CompanyMark name={m.job.company} />
                        <div className="job-title">
                          <button onClick={() => setSelected(m)}>
                            {m.job.title}
                          </button>
                          <small>
                            {m.job.company} <span>· Synthetic</span>
                          </small>
                        </div>
                        <div className="score">
                          <strong>{m.score}</strong>
                          <span>compatibility</span>
                        </div>
                      </div>
                      <JobMeta job={m.job} />
                      <p>{m.job.description}</p>
                      <div className="chip-wrap">
                        {m.job.required_skills.map((s) => (
                          <Tag key={s}>{s}</Tag>
                        ))}
                      </div>
                      <div className="match-rationale">
                        <Sparkles size={14} />
                        <span>{m.explanation.summary}</span>
                      </div>
                      <div className="match-card-bottom">
                        <button
                          className="text-link"
                          onClick={() => setSelected(m)}
                        >
                          Why this match <ArrowUpRight size={14} />
                        </button>
                        <span className="quiet">
                          Posted {date(m.job.posted_date)}
                        </span>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => save.mutate(m)}
                          disabled={save.isPending || saved.has(m.job.id)}
                        >
                          {saved.has(m.job.id) ? (
                            <>
                              <Check size={14} />
                              Saved
                            </>
                          ) : (
                            <>
                              <Plus size={14} />
                              Save job
                            </>
                          )}
                        </Button>
                      </div>
                    </article>
                  ))}
                  {!matches.data?.results.length && (
                    <Empty
                      title="No verified matches yet"
                      text="Inspect your hard constraints or open needs-verification to see missing evidence."
                    />
                  )}
                </div>
              ) : (
                <div className="panel exclusion-list">
                  {(tab === "verification"
                    ? matches.data?.needs_verification
                    : matches.data?.excluded
                  )?.map((item) => (
                    <div key={item.job.id}>
                      <strong>{item.job.title}</strong>
                      <small>{item.job.company} · Synthetic</small>
                      <div className="chip-wrap">
                        {item.reasons.map((r) => (
                          <Tag key={r}>{label(r.replace(":", " · "))}</Tag>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
          {matches.data && (
            <p className="retrieval-note">
              {matches.data.retrieval_backend === "postgresql_fts_pgvector"
                ? "PostgreSQL full-text + pgvector"
                : "Local lexical + feature-hash cosine"}{" "}
              · RRF fusion · {matches.data.retrieval_ms}ms retrieval ·{" "}
              {matches.data.ranking_ms}ms ranking · Displaying{" "}
              {matches.data.results.length} of {matches.data.eligible_count}{" "}
              eligible
            </p>
          )}
        </div>
        <aside className="match-sidebar">
          <section className="panel">
            <div className="section-heading">
              <h3>Your matching context</h3>
              <LayersIcon />
            </div>
            {prefs
              .filter((p) => p.constraint_type === "hard")
              .map((p) => (
                <div className="context-row" key={p.id}>
                  <ShieldCheck size={14} />
                  <div>
                    <small>{label(p.category)}</small>
                    <strong>{p.value.map(label).join(" + ")}</strong>
                  </div>
                </div>
              ))}
            {!prefs.length && (
              <p>No preferences yet. Add them in Career Memory.</p>
            )}
            <div className="context-divider" />
            {prefs
              .filter((p) => p.constraint_type === "soft")
              .map((p) => (
                <div className="context-row" key={p.id}>
                  <span className="soft-dot" />
                  <div>
                    <small>{label(p.category)}</small>
                    <strong>{p.value.map(label).join(" + ")}</strong>
                  </div>
                </div>
              ))}
            <Link href="/memory" className="text-link">
              Edit career memory <ArrowRight size={14} />
            </Link>
          </section>
          <section className="possibility-note">
            <span className="eyebrow">WHAT IF?</span>
            <h3>
              A little flexibility.
              <br />
              New possibilities.
            </h3>
            <p>
              Compare your current matches with remote or Bengaluru
              opportunities.
            </p>
            <Button
              variant="outline"
              onClick={() =>
                onPreview([
                  {
                    category: "work_location",
                    value: ["remote", "bengaluru"],
                    constraint_type: "hard",
                    source_text:
                      "Remote or Bengaluru opportunities are acceptable.",
                  },
                ])
              }
            >
              Preview the impact <ArrowUpRight size={14} />
            </Button>
          </section>
          <p className="fine-print">
            Scores are documented initial heuristics. Missing salary or
            eligibility data is never treated as verified.
          </p>
        </aside>
      </div>
      <Modal
        open={!!selected}
        onClose={() => setSelected(null)}
        title={selected?.job.title ?? "Match explanation"}
        description={
          selected
            ? `${selected.job.company} · Synthetic opportunity`
            : "Evidence and uncertainties"
        }
      >
        {selected && (
          <>
            <JobMeta job={selected.job} />
            <JobFacts job={selected.job} />
            <Evidence explanation={selected.explanation} />
            <div className="dimension-list">
              {Object.entries(selected.dimensions).map(([k, v]) => (
                <div key={k}>
                  <span>{label(k)}</span>
                  <div className="meter">
                    <span style={{ width: percent(v) }} />
                  </div>
                  <strong>{percent(v)}</strong>
                </div>
              ))}
            </div>
            <Button
              onClick={() => save.mutate(selected)}
              disabled={save.isPending || saved.has(selected.job.id)}
            >
              {saved.has(selected.job.id)
                ? "Already saved"
                : "Save to application tracker"}
            </Button>
          </>
        )}
      </Modal>
    </>
  );
}
