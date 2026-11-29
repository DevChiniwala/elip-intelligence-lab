"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  ArrowUpRight,
  MessageSquare,
  RefreshCw,
  Search,
  ShieldCheck,
} from "lucide-react";
import { api } from "@/lib/api";
import type { Change, Demo, Insights, Matches, Preference } from "@/lib/types";
import { label } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import {
  LayersIcon,
  Loading,
  ErrorState,
  Kicker,
  Tag,
  JobMeta,
  Stat,
  CompanyMark,
} from "./common";

export function Overview({
  demo,
  prefs,
  load,
  loading,
  onPreview,
}: {
  demo: Demo;
  prefs: Preference[];
  load: () => void;
  loading: boolean;
  onPreview: (c: Change[]) => void;
}) {
  const insights = useQuery({
    queryKey: ["insights"],
    queryFn: () => api<Insights>("/insights"),
  });
  const matches = useQuery({
    queryKey: ["matches", ""],
    queryFn: () => api<Matches>("/matches/search", "POST", {}),
  });
  return (
    <>
      <div className="page-header">
        <div>
          <Kicker>YOUR NEXT CHAPTER</Kicker>
          <h1>
            A career that evolves
            <br />
            with you<span className="gold">.</span>
          </h1>
          <p>Your ambitions change. Your career intelligence should, too.</p>
        </div>
        <Button variant="outline" onClick={load} disabled={loading}>
          <RefreshCw size={15} />
          {loading ? "Loading scenario…" : "Load canonical demo"}
        </Button>
      </div>
      <Link href="/chat" className="conversation-launch">
        <MessageSquare size={19} />
        <div>
          <strong>Start with a conversation.</strong>
          <span>
            Draft a preference, search without saving, or recall what matters.
          </span>
        </div>
        <ArrowRight size={18} />
      </Link>
      <div className="overview-hero">
        <div>
          <span className="eyebrow">THE MEMORY → MATCH LOOP</span>
          <h2>
            Change your mind.
            <br />
            See the possibilities.
          </h2>
          <p>
            Open to a new city? Preview the opportunities it unlocks, before
            changing what we remember.
          </p>
          <Button
            onClick={() =>
              onPreview([
                {
                  category: "work_location",
                  value: ["remote", "bengaluru"],
                  constraint_type: "hard",
                  source_text: "I am now open to remote or Bengaluru roles.",
                },
              ])
            }
          >
            Preview Bengaluru opportunities <ArrowRight size={15} />
          </Button>
          <small>Same jobs. Same ranking model. One preference changed.</small>
        </div>
        <div className="hero-diagram">
          <div className="diagram-step">
            <span className="diagram-dot">
              <MessageSquare size={17} />
            </span>
            <div>
              <small>EXAMPLE UPDATE</small>
              <strong>“I’m open to Bengaluru, too.”</strong>
            </div>
          </div>
          <div className="diagram-line" />
          <div className="diagram-step">
            <span className="diagram-dot amber">
              <LayersIcon />
            </span>
            <div>
              <small>CAREER MEMORY</small>
              <strong>Remote → Remote + Bengaluru</strong>
            </div>
          </div>
          <div className="diagram-line" />
          <div className="diagram-step">
            <span className="diagram-dot green">
              <Search size={17} />
            </span>
            <div>
              <small>MATCH IMPACT PREVIEW</small>
              <strong>Compare. Understand. Confirm.</strong>
            </div>
          </div>
        </div>
      </div>
      <div className="stat-grid">
        <Stat
          title="Active preferences"
          value={prefs.length}
          note="Structured, versioned memory"
        />
        <Stat
          title="Eligible opportunities"
          value={matches.data?.eligible_count ?? "—"}
          note={`From ${demo.corpus_size} synthetic jobs`}
        />
        <Stat
          title="In your pipeline"
          value={insights.data?.total_applications ?? "—"}
          note="Persisted application records"
        />
        <Stat
          title="Memory revision"
          value={`v${demo.revision}`}
          note="Updates preserve your history"
        />
      </div>
      <div className="two-column">
        <section className="panel">
          <div className="section-heading">
            <div>
              <h2>A few possibilities</h2>
              <p>Ranked against what matters to you.</p>
            </div>
            <Link href="/matches">
              All matches <ArrowUpRight size={15} />
            </Link>
          </div>
          {matches.isPending ? (
            <Loading />
          ) : matches.error ? (
            <ErrorState error={matches.error} retry={() => matches.refetch()} />
          ) : (
            matches.data?.results.slice(0, 3).map((m) => (
              <Link className="compact-job" href="/matches" key={m.job.id}>
                <CompanyMark name={m.job.company} />
                <div>
                  <strong>{m.job.title}</strong>
                  <small>{m.job.company} · Synthetic</small>
                  <JobMeta job={m.job} />
                </div>
                <span className="score-small">
                  {m.score}
                  <small>fit score</small>
                </span>
              </Link>
            ))
          )}
        </section>
        <section className="panel">
          <div className="section-heading">
            <div>
              <h2>Your career, in context</h2>
              <p>Remembered with a source. Always editable.</p>
            </div>
          </div>
          <div className="profile-summary">
            <span className="avatar large">AM</span>
            <div>
              <strong>{demo.profile.name}</strong>
              <small>
                Applied AI · {demo.profile.years_experience} years · Synthetic
                profile
              </small>
            </div>
          </div>
          <p className="body-copy">{demo.profile.summary}</p>
          <div className="chip-wrap">
            {demo.profile.skills.map((s) => (
              <Tag key={s}>{s}</Tag>
            ))}
          </div>
          <div className="remembered-list">
            {prefs.slice(0, 3).map((p) => (
              <div key={p.id}>
                <span>{label(p.category)}</span>
                <strong>{p.value.map(label).join(" · ")}</strong>
              </div>
            ))}
          </div>
          <Link className="text-link" href="/memory">
            Inspect career memory <ArrowRight size={14} />
          </Link>
        </section>
      </div>
      <div className="quiet-callout">
        <ShieldCheck size={18} />
        <p>
          <strong>Intelligence you can inspect.</strong> Every match has
          evidence. Every preference has a history. Every change stays in your
          hands.
        </p>
        <Link href="/evaluations">
          Check the evidence <ArrowUpRight size={14} />
        </Link>
      </div>
    </>
  );
}
