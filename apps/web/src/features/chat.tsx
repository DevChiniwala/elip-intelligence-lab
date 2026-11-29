"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import {
  ArrowRight,
  Check,
  History,
  MessageSquare,
  Plus,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { api } from "@/lib/api";
import type {
  AppRecord,
  CareerTurn,
  ConversationDetail,
  ConversationSummary,
  Match,
  Preference,
} from "@/lib/types";
import { date, label } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/dialog";
import { useNotice } from "@/components/providers";
import {
  CompanyMark,
  Empty,
  ErrorState,
  Evidence,
  JobFacts,
  JobMeta,
  Kicker,
  Loading,
  Tag,
} from "./common";
import { canonical } from "./constants";
import { RecallResults } from "./memory-knowledge";

type Scope = "remember" | "search" | "recall";
const scopeNames = {
  remember: "Remember this",
  search: "This search only",
  recall: "Recall memory",
};

export function CareerChat({
  prefs,
  revision,
  mode,
  onReviewDraft,
  previewPending,
}: {
  prefs: Preference[];
  revision: number;
  mode: string;
  onReviewDraft: (conversationId: string, messageId: string) => void;
  previewPending: boolean;
}) {
  const client = useQueryClient(),
    notice = useNotice();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [text, setText] = useState("");
  const [scope, setScope] = useState<Scope>("remember");
  const [recallScope, setRecallScope] = useState("current");
  const [location, setLocation] = useState("");
  const [avoid, setAvoid] = useState("");
  const [strength, setStrength] = useState<"hard" | "soft">("soft");
  const [selectedMatch, setSelectedMatch] = useState<Match | null>(null);
  const turnsRef = useRef<HTMLDivElement>(null);
  const threads = useInfiniteQuery({
    queryKey: ["conversations"],
    initialPageParam: "",
    queryFn: ({ pageParam }) =>
      api<{ conversations: ConversationSummary[]; next_cursor: string | null }>(
        `/conversations?limit=20${pageParam ? `&before=${pageParam}` : ""}`,
      ),
    getNextPageParam: (last) => last.next_cursor ?? undefined,
    select: (data) => ({
      conversations: data.pages.flatMap((page) => page.conversations),
    }),
  });
  const conversationId = selectedId ?? threads.data?.conversations[0]?.id;
  const thread = useInfiniteQuery({
    queryKey: ["conversation", conversationId],
    initialPageParam: "",
    queryFn: ({ pageParam }) =>
      api<ConversationDetail>(
        `/conversations/${conversationId}?limit=30${pageParam ? `&before=${pageParam}` : ""}`,
      ),
    getNextPageParam: (last) => last.next_cursor ?? undefined,
    select: (data) => ({
      messages: [...data.pages].reverse().flatMap((page) => page.messages),
    }),
    enabled: !!conversationId,
  });
  useEffect(() => {
    if (turnsRef.current)
      turnsRef.current.scrollTop = turnsRef.current.scrollHeight;
  }, [thread.data?.messages.length]);
  const applications = useQuery({
    queryKey: ["applications"],
    queryFn: () => api<{ applications: AppRecord[] }>("/applications"),
  });
  const saved = new Set(
    applications.data?.applications.map((item) => item.job_id),
  );
  const create = useMutation({
    mutationFn: () => api<{ id: string }>("/conversations", "POST"),
    onSuccess: (result) => {
      setSelectedId(result.id);
      client.invalidateQueries({ queryKey: ["conversations"] });
    },
    onError: (error: Error) => notice(error.message, true),
  });
  const send = useMutation({
    mutationFn: async () => {
      const id =
        conversationId ??
        (await api<{ id: string }>("/conversations", "POST")).id;
      const result = await api<CareerTurn>(
        `/conversations/${id}/turns`,
        "POST",
        {
          text:
            scope === "recall" && !text.trim()
              ? "Show my active saved career memory."
              : text,
          scope,
          recall_scope: recallScope,
          expected_revision: revision,
          ...(scope === "search"
            ? {
                context: {
                  work_locations: location ? [location] : [],
                  exclusions: avoid.trim()
                    ? [{ term: avoid.trim(), constraint_type: strength }]
                    : [],
                },
              }
            : {}),
        },
      );
      return { id, result };
    },
    onSuccess: ({ id }) => {
      setSelectedId(id);
      setText("");
      client.invalidateQueries({ queryKey: ["conversations"] });
      client.invalidateQueries({ queryKey: ["conversation", id] });
    },
    onError: (error: Error) => notice(error.message, true),
  });
  const save = useMutation({
    mutationFn: (match: Match) =>
      api("/applications", "POST", {
        job_id: match.job.id,
        match_result_id: match.match_result_id,
      }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["applications"] });
      client.invalidateQueries({ queryKey: ["insights"] });
      notice("Opportunity saved with its original recommendation context.");
    },
    onError: (error: Error) => notice(error.message, true),
  });
  const busy = send.isPending || create.isPending;
  return (
    <>
      <div className="page-header compact">
        <div>
          <Kicker>A CONVERSATION WITH CONTINUITY</Kicker>
          <h1>Your next move starts here.</h1>
          <p>Explore an idea. Inspect what changes. Keep the final say.</p>
        </div>
        <Tag>
          {mode === "demo" ? "Deterministic demo" : "Live extraction"} ·
          Synthetic workspace
        </Tag>
      </div>
      <div className="career-chat-layout">
        <section
          className="career-conversation"
          aria-label="Career conversation"
        >
          <div className="thread-toolbar">
            <History size={16} />
            <label className="sr-only" htmlFor="career-thread">
              Recent conversations
            </label>
            <select
              id="career-thread"
              value={conversationId ?? ""}
              disabled={busy || threads.isPending}
              onChange={(event) => setSelectedId(event.target.value)}
            >
              {!threads.data?.conversations.length && (
                <option value="">Your first conversation</option>
              )}
              {threads.data?.conversations.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.title}
                </option>
              ))}
            </select>
            {threads.hasNextPage && (
              <button
                type="button"
                className="text-link"
                disabled={threads.isFetchingNextPage}
                onClick={() => threads.fetchNextPage()}
              >
                Load older conversations
              </button>
            )}
            <Button
              variant="ghost"
              size="sm"
              onClick={() => create.mutate()}
              disabled={busy}
            >
              <Plus size={14} /> New conversation
            </Button>
          </div>
          {threads.error ? (
            <ErrorState error={threads.error} retry={() => threads.refetch()} />
          ) : null}
          {conversationId && thread.isPending ? (
            <Loading />
          ) : thread.error ? (
            <ErrorState error={thread.error} retry={() => thread.refetch()} />
          ) : (
            <div
              className="career-turns"
              ref={turnsRef}
              aria-label="Persisted conversation messages"
            >
              {!thread.data?.messages.length && (
                <div className="chat-welcome">
                  <span className="spark-mark">
                    <MessageSquare size={22} />
                  </span>
                  <h2>
                    More than a conversation.
                    <br />A memory you can inspect.
                  </h2>
                  <p>
                    Tell us what matters. Drafts, saved preferences and
                    temporary searches stay visibly separate.
                  </p>
                  <div className="chat-starting-points">
                    <button
                      onClick={() => {
                        setScope("remember");
                        setText(canonical);
                      }}
                    >
                      Build my career memory <ArrowRight size={15} />
                    </button>
                    <button
                      onClick={() => {
                        setScope("search");
                        setText("Applied AI agent infrastructure python");
                      }}
                    >
                      Explore relevant opportunities <ArrowRight size={15} />
                    </button>
                  </div>
                </div>
              )}
              {thread.hasNextPage && (
                <Button
                  variant="outline"
                  size="sm"
                  disabled={thread.isFetchingNextPage}
                  onClick={() => thread.fetchNextPage()}
                >
                  Load earlier messages
                </Button>
              )}
              {thread.data?.messages.map((message) => (
                <article className="career-turn" key={message.id}>
                  <div className="turn-user">
                    <span className="turn-author">
                      You <small>{date(message.created_at)}</small>
                    </span>
                    <p>{message.text}</p>
                  </div>
                  <div className="turn-response">
                    <span className="turn-author">
                      <Sparkles size={14} /> Intelligence Lab{" "}
                      <Tag>
                        {message.scope
                          ? scopeNames[message.scope]
                          : "Earlier extraction"}
                      </Tag>
                    </span>
                    <p>
                      {message.assistant_text ??
                        "Earlier extraction record. Inspect Career Memory for current saved preferences."}
                    </p>
                    {message.scope === "remember" &&
                      !!(
                        message.preferences?.length || message.items?.length
                      ) &&
                      !message.clarification && (
                        <div className="conversation-draft">
                          <div className="row-between">
                            <strong>
                              Proposed memory · based on v
                              {message.base_revision}
                            </strong>
                            <Tag>{label(message.draft_status ?? "draft")}</Tag>
                          </div>
                          {message.preferences?.map((change) => (
                            <div className="draft-change" key={change.category}>
                              <span>
                                {label(change.category)} ·{" "}
                                {change.operation ?? "replace"}{" "}
                                <small>
                                  {change.constraint_type === "hard"
                                    ? "Required"
                                    : "Preferred"}
                                </small>
                              </span>
                              <div>
                                <del>
                                  {message.prior_preferences
                                    ?.find(
                                      (p) => p.category === change.category,
                                    )
                                    ?.value.map(label)
                                    .join(" + ") ?? "Not yet saved"}
                                </del>
                                <ArrowRight size={13} />
                                <strong>
                                  {change.value.map(label).join(" + ")}
                                </strong>
                              </div>
                            </div>
                          ))}
                          {message.items?.map((item, index) => (
                            <div
                              className="draft-change"
                              key={`${item.kind}-${index}`}
                            >
                              <span>
                                {label(item.kind)} · {item.claim_type}
                              </span>
                              <strong>{item.title}</strong>
                              <p>{item.text}</p>
                            </div>
                          ))}
                          {message.draft_status === "committed" ? (
                            <p className="draft-saved">
                              <Check size={14} /> Saved through an explicit
                              impact preview.
                            </p>
                          ) : message.draft_status === "stale" ? (
                            <p>
                              Saved memory has changed since this draft. Send a
                              new update to compare safely.
                            </p>
                          ) : (
                            <Button
                              size="sm"
                              variant="outline"
                              disabled={previewPending}
                              onClick={() =>
                                onReviewDraft(conversationId!, message.id)
                              }
                            >
                              Review match impact <ArrowRight size={14} />
                            </Button>
                          )}
                        </div>
                      )}
                    {!!message.issues?.length && (
                      <div className="inline-info">
                        {message.issues.join(" ")}
                      </div>
                    )}
                    {message.memory_results && (
                      <RecallResults data={message.memory_results} />
                    )}
                    {message.remembered_preferences && (
                      <div className="recall-snapshot">
                        {message.remembered_preferences.map((preference) => (
                          <div key={preference.id}>
                            <span>{label(preference.category)}</span>
                            <strong>
                              {preference.value.map(label).join(" + ")}
                            </strong>
                            <Tag hard={preference.constraint_type === "hard"}>
                              {preference.constraint_type}
                            </Tag>
                          </div>
                        ))}
                        {!message.remembered_preferences.length && (
                          <p>
                            No active preferences. Start with a memory draft; no
                            values have been assumed.
                          </p>
                        )}
                        <small>
                          Point-in-time recall at v{message.base_revision}. The
                          rail shows current memory.
                        </small>
                      </div>
                    )}
                    {message.matches && (
                      <div className="conversation-matches">
                        <small>
                          Saved result snapshot · memory v
                          {message.base_revision} · {message.verification_count}{" "}
                          need verification · {message.excluded_count} excluded
                        </small>
                        {!!(
                          message.matches.search_context.work_locations
                            .length ||
                          message.matches.search_context.exclusions.length
                        ) && (
                          <p className="search-scope-note">
                            Only this search:{" "}
                            {[
                              ...message.matches.search_context.work_locations,
                              ...message.matches.search_context.exclusions.map(
                                (e) =>
                                  `${e.constraint_type === "hard" ? "exclude" : "prefer less"} ${e.term}`,
                              ),
                            ].join("; ")}
                          </p>
                        )}
                        {message.matches.results.map((match) => (
                          <div className="conversation-job" key={match.job.id}>
                            <div className="conversation-job-title">
                              <CompanyMark name={match.job.company} />
                              <div>
                                <button onClick={() => setSelectedMatch(match)}>
                                  {match.job.title}
                                </button>
                                <small>{match.job.company} · Synthetic</small>
                              </div>
                              <span className="conversation-score">
                                {match.score}
                                <small>compatibility</small>
                              </span>
                            </div>
                            <JobMeta job={match.job} />
                            <p>{match.explanation.summary}</p>
                            <div className="row-between">
                              <button
                                className="text-link"
                                onClick={() => setSelectedMatch(match)}
                              >
                                Inspect evidence <ArrowRight size={13} />
                              </button>
                              <Button
                                size="sm"
                                variant="outline"
                                disabled={
                                  save.isPending || saved.has(match.job.id)
                                }
                                onClick={() => save.mutate(match)}
                              >
                                {saved.has(match.job.id)
                                  ? "Saved"
                                  : "Save opportunity"}
                              </Button>
                            </div>
                          </div>
                        ))}
                        {!message.matches.results.length && (
                          <Empty
                            title="No verified matches for this search"
                            text="Your hard constraints were preserved. Inspect the filters or explore needs-verification in Job Matches."
                          />
                        )}
                      </div>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
          <form
            className="career-composer"
            onSubmit={(event) => {
              event.preventDefault();
              send.mutate();
            }}
          >
            <div className="scope-selector" aria-label="Conversation scope">
              {(Object.keys(scopeNames) as Scope[]).map((value) => (
                <button
                  key={value}
                  type="button"
                  aria-pressed={scope === value}
                  onClick={() => setScope(value)}
                >
                  {scopeNames[value]}
                </button>
              ))}
            </div>
            <p className="scope-description">
              {scope === "remember"
                ? "Propose a lasting change. Nothing is saved until you review and confirm its impact."
                : scope === "search"
                  ? "Search now, without changing memory. Use the controls for strict filters; text expresses role and skill interests."
                  : "Ask about a project, skill or earlier conversation. Choose whether historical evidence belongs in the answer."}
            </p>
            {
              <>
                <label className="sr-only" htmlFor="conversation-message">
                  Career message
                </label>
                <textarea
                  id="conversation-message"
                  value={text}
                  onChange={(event) => setText(event.target.value)}
                  maxLength={scope === "search" ? 500 : 4000}
                  required={scope !== "recall"}
                  placeholder={
                    scope === "remember"
                      ? "I am now open to remote or Bengaluru roles…"
                      : scope === "recall"
                        ? "What did I build with Kubernetes?"
                        : "Applied AI, agents, backend infrastructure…"
                  }
                />
              </>
            }
            {scope === "recall" && (
              <label>
                Recall scope
                <select
                  value={recallScope}
                  onChange={(e) => setRecallScope(e.target.value)}
                >
                  <option value="current">Current confirmed memory</option>
                  <option value="history">All memory versions</option>
                  <option value="conversations">Conversations</option>
                  <option value="all">Everything</option>
                </select>
              </label>
            )}
            {scope === "search" && (
              <div className="context-fields chat-context-fields">
                <label>
                  Location
                  <select
                    aria-label="Chat search location"
                    value={location}
                    onChange={(event) => setLocation(event.target.value)}
                  >
                    <option value="">Use saved memory</option>
                    <option value="remote">Remote</option>
                    <option value="bengaluru">Bengaluru</option>
                    <option value="gurugram">Gurugram</option>
                  </select>
                </label>
                <label>
                  Avoid keyword
                  <input
                    aria-label="Chat search negative keyword"
                    value={avoid}
                    onChange={(event) => setAvoid(event.target.value)}
                    maxLength={80}
                    placeholder="e.g. frontend"
                  />
                </label>
                <label>
                  Strength
                  <select
                    aria-label="Chat negative strength"
                    value={strength}
                    onChange={(event) =>
                      setStrength(event.target.value as "hard" | "soft")
                    }
                  >
                    <option value="soft">Prefer less</option>
                    <option value="hard">Exclude</option>
                  </select>
                </label>
              </div>
            )}
            <div className="composer-bottom">
              <small>
                {scope === "remember"
                  ? `${mode === "demo" ? "Deterministic vocabulary extraction" : "Structured provider extraction"} · every change is reviewed`
                  : scope === "search"
                    ? "Real ranking · filters remain until cleared in this composer"
                    : `Current memory: v${revision}`}
              </small>
              <Button disabled={busy || (scope !== "recall" && !text.trim())}>
                {send.isPending
                  ? "Working…"
                  : scope === "recall"
                    ? "Recall saved memory"
                    : scope === "search"
                      ? "Find opportunities"
                      : "Propose memory update"}
                <Send size={14} />
              </Button>
            </div>
            {scope === "search" && (location || avoid) && (
              <button
                type="button"
                className="text-link"
                onClick={() => {
                  setLocation("");
                  setAvoid("");
                }}
              >
                Clear search filters
              </button>
            )}
          </form>
        </section>
        <aside className="chat-memory-rail">
          <section className="panel">
            <div className="section-heading">
              <div>
                <span className="eyebrow">SAVED, NOT ASSUMED</span>
                <h2>Your career memory</h2>
              </div>
              <Tag>v{revision}</Tag>
            </div>
            <p className="rail-intro">
              Current preferences, shared across conversations. Temporary search
              filters do not appear here.
            </p>
            {prefs.map((preference) => (
              <div className="rail-preference" key={preference.id}>
                <div>
                  {preference.constraint_type === "hard" ? (
                    <ShieldCheck size={13} />
                  ) : (
                    <span className="soft-dot" />
                  )}
                  <small>{label(preference.category)}</small>
                </div>
                <strong>{preference.value.map(label).join(" + ")}</strong>
                <small>
                  {preference.constraint_type === "hard"
                    ? "Required"
                    : "Preferred"}{" "}
                  · version {preference.version}
                  {preference.valid_to
                    ? ` · until ${date(preference.valid_to)}`
                    : ""}
                </small>
              </div>
            ))}
            {!prefs.length && (
              <p className="body-copy">
                No saved preferences yet. Start with the demo profile or add a
                preference in Career Memory.
              </p>
            )}
            <Link className="text-link" href="/memory">
              Inspect sources & history <ArrowRight size={14} />
            </Link>
          </section>
          <div className="chat-principle">
            <ShieldCheck size={18} />
            <h3>Continuity, with control.</h3>
            <p>
              Conversation drafts are not facts. Required preferences filter
              jobs; preferred ones shape their order. Scores are compatibility
              heuristics, not hiring odds.
            </p>
          </div>
        </aside>
      </div>
      <Modal
        open={!!selectedMatch}
        onClose={() => setSelectedMatch(null)}
        title={selectedMatch?.job.title ?? "Job evidence"}
        description={
          selectedMatch
            ? `${selectedMatch.job.company} · Synthetic opportunity`
            : ""
        }
      >
        {selectedMatch && (
          <>
            <JobMeta job={selectedMatch.job} />
            <JobFacts job={selectedMatch.job} />
            <Evidence explanation={selectedMatch.explanation} />
            <Button
              disabled={save.isPending || saved.has(selectedMatch.job.id)}
              onClick={() => save.mutate(selectedMatch)}
            >
              {saved.has(selectedMatch.job.id)
                ? "Already saved"
                : "Save to application tracker"}
            </Button>
          </>
        )}
      </Modal>
    </>
  );
}
