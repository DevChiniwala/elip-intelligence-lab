"use client";

import { useId, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, History, Plus, Search, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import type {
  CareerItem,
  CareerItemInput,
  MemoryPreviewHandler,
  MemoryRecall,
} from "@/lib/types";
import { date, label } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/dialog";
import { useNotice } from "@/components/providers";
import { Empty, ErrorState, Loading, Tag } from "./common";

export function VocabularyInput({
  value,
  onChange,
  kind,
  ...props
}: {
  value: string;
  onChange: (value: string) => void;
  kind?: string;
  required?: boolean;
  placeholder?: string;
  maxLength?: number;
}) {
  const id = useId();
  const last = value.split(",").at(-1)?.trim() ?? "";
  const lookup = useQuery({
    queryKey: ["vocabulary", kind, last],
    queryFn: () =>
      api<{
        concepts: {
          id: string;
          label: string;
          value: string;
          aliases: string[];
        }[];
      }>(
        `/memory/vocabulary?q=${encodeURIComponent(last)}&limit=25${kind ? `&kind=${kind}` : ""}`,
      ),
    staleTime: 60_000,
  });
  const prefix = value.includes(",")
    ? value.slice(0, value.lastIndexOf(",") + 1) + " "
    : "";
  return (
    <>
      <input
        {...props}
        list={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      <datalist id={id}>
        {lookup.data?.concepts.map((concept) => (
          <option key={concept.id} value={prefix + concept.value}>
            {concept.label} · {concept.aliases.slice(0, 3).join(", ")}
          </option>
        ))}
      </datalist>
    </>
  );
}

export function RecallResults({
  data,
  onInspect,
}: {
  data: MemoryRecall;
  onInspect?: (id: string) => void;
}) {
  return (
    <div className="memory-recall-results">
      <div className="row-between">
        <strong>
          {data.total} relevant {data.total === 1 ? "source" : "sources"}
        </strong>
        <small>
          {data.retrieval_ms.toFixed(0)} ms · {data.index.documents} indexed
        </small>
      </div>
      {!data.results.length && (
        <Empty
          title="No relevant memory found"
          text="Try a different term or choose conversations and history. No memory is invented to fill this result."
        />
      )}
      {data.results.map((result) => (
        <article className="recall-result" key={result.id}>
          <div className="row-between">
            <strong>{result.title}</strong>
            <Tag>{result.state}</Tag>
          </div>
          <blockquote>{result.quote}</blockquote>
          <small>
            {result.source_kind}
            {result.version ? ` · v${result.version}` : ""} ·{" "}
            {date(result.recorded_at)}
          </small>
          <code className="source-reference">{result.reference}</code>
          {result.source_reference && (
            <small>Origin: {result.source_reference}</small>
          )}
          {onInspect && result.source_kind === "item" && (
            <button
              className="text-link"
              onClick={() => onInspect(result.record_id)}
            >
              Inspect item history
            </button>
          )}
        </article>
      ))}
      <p className="quiet">
        {data.method}. Conversation quotations and historical records are
        evidence, not active requirements.
      </p>
    </div>
  );
}

const kinds: CareerItemInput["kind"][] = [
  "skill",
  "project",
  "experience",
  "achievement",
  "education",
  "goal",
  "context",
  "avoidance",
];

function operationFor(
  item: CareerItem,
  operation: "update" | "retract",
): CareerItemInput {
  return {
    id: item.id,
    kind: item.kind,
    title: item.title,
    text: item.text,
    terms: item.terms,
    claim_type: item.claim_type,
    constraint_type: item.constraint_type,
    target: item.target,
    source_type: "user_confirmed",
    source_text: item.source_text,
    source_reference: item.version_id,
    operation,
    valid_to: item.valid_to,
  };
}

export function CareerKnowledge({
  revision,
  onPreview,
  pending,
}: {
  revision: number;
  onPreview: MemoryPreviewHandler;
  pending: boolean;
}) {
  const client = useQueryClient(),
    notice = useNotice();
  const [query, setQuery] = useState("");
  const [submitted, setSubmitted] = useState("");
  const [scope, setScope] = useState("current");
  const [editing, setEditing] = useState<CareerItem | "new" | null>(null);
  const [selected, setSelected] = useState<Pick<CareerItem, "id"> | null>(null);
  const [deleting, setDeleting] = useState<CareerItem | null>(null);
  const items = useQuery({
    queryKey: ["career-items"],
    queryFn: () => api<{ items: CareerItem[] }>("/memory/items"),
  });
  const catalog = useQuery({
    queryKey: ["vocabulary-summary"],
    queryFn: () =>
      api<{ catalog_size: number; total: number }>(
        "/memory/vocabulary?kind=role&limit=1",
      ),
  });
  const results = useQuery({
    queryKey: ["memory-recall", submitted, scope, revision],
    queryFn: () =>
      api<MemoryRecall>(
        `/memory/search?q=${encodeURIComponent(submitted)}&scope=${scope}`,
      ),
    enabled: !!submitted,
  });
  const history = useQuery({
    queryKey: ["item-history", selected?.id],
    queryFn: () =>
      api<{ history: CareerItem[] }>(`/memory/items/${selected?.id}/history`),
    enabled: !!selected,
  });
  const remove = useMutation({
    mutationFn: () =>
      api(
        `/memory/items/${deleting?.id}?expected_revision=${revision}`,
        "DELETE",
      ),
    onSuccess: () => {
      setDeleting(null);
      client.invalidateQueries();
      notice(
        "Memory item and every version deleted. Copied snapshots and recall index were redacted.",
      );
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const reindex = useMutation({
    mutationFn: () => api("/memory/reindex", "POST"),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["memory-recall"] });
      notice("Source index rebuilt. Structured memory is unchanged.");
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const propose = (item: CareerItemInput) => {
    setEditing(null);
    setSelected(null);
    onPreview([], undefined, [item]);
  };
  return (
    <section className="career-knowledge">
      <div className="section-heading">
        <div>
          <h2>A fuller picture of you</h2>
          <p>
            Projects, experience, learning and goals — with their original
            sources.
          </p>
        </div>
        <Button variant="outline" onClick={() => setEditing("new")}>
          <Plus size={15} />
          Add career item
        </Button>
      </div>
      <div className="memory-search-box">
        <form
          className="memory-search-form"
          onSubmit={(e) => {
            e.preventDefault();
            setSubmitted(query.trim());
          }}
        >
          <label>
            Find a memory
            <input
              aria-label="Search career memory"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="What did I build with Kubernetes?"
              required
              maxLength={500}
            />
          </label>
          <label>
            Search scope
            <select value={scope} onChange={(e) => setScope(e.target.value)}>
              <option value="current">Current confirmed</option>
              <option value="history">All memory versions</option>
              <option value="conversations">Conversations</option>
              <option value="all">Everything</option>
            </select>
          </label>
          <Button disabled={!query.trim()}>
            <Search size={15} />
            Find sources
          </Button>
        </form>
        <div className="row-between">
          <small>
            {catalog.data
              ? `${catalog.data.catalog_size} curated concepts · ${catalog.data.total} role families`
              : "Loading vocabulary…"}{" "}
            · aliases do not imply qualifications
          </small>
          <button
            className="text-link"
            disabled={reindex.isPending}
            onClick={() => reindex.mutate()}
          >
            Rebuild recall index
          </button>
        </div>
        {submitted &&
          (results.isPending ? (
            <Loading />
          ) : results.error ? (
            <ErrorState error={results.error} retry={() => results.refetch()} />
          ) : (
            results.data && (
              <RecallResults
                data={results.data}
                onInspect={(id) => setSelected({ id })}
              />
            )
          ))}
      </div>
      {items.isPending ? (
        <Loading />
      ) : items.error ? (
        <ErrorState error={items.error} retry={() => items.refetch()} />
      ) : !items.data?.items.length ? (
        <p className="knowledge-empty">
          Your career context is empty. Try “I built an observability tool using
          Python and OpenTelemetry” or add an item. Your preferences below
          already work independently.
        </p>
      ) : (
        <div className="knowledge-grid">
          {items.data.items.map((item) => (
            <article className="knowledge-card" key={item.id}>
              <div className="row-between">
                <span className="eyebrow">{label(item.kind)}</span>
                <Tag hard={item.constraint_type === "hard"}>
                  {item.kind === "avoidance"
                    ? item.constraint_type
                    : item.claim_type}
                </Tag>
              </div>
              <h3>{item.title}</h3>
              <p>{item.text}</p>
              <small>{item.terms.join(" · ")}</small>
              <div className="preference-bottom">
                <small>
                  v{item.version} · {date(item.recorded_at)}
                  {item.valid_to ? ` · until ${date(item.valid_to)}` : ""}
                </small>
                <div>
                  <button
                    onClick={() => setEditing(item)}
                    aria-label={`Edit ${item.title}`}
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => setSelected(item)}
                    aria-label={`History of ${item.title}`}
                  >
                    <History size={14} />
                  </button>
                  <button
                    onClick={() => setDeleting(item)}
                    aria-label={`Delete ${item.title}`}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
      <Modal
        open={!!editing}
        onClose={() => setEditing(null)}
        title={
          editing === "new"
            ? "Remember career context"
            : "Correct a career item"
        }
        description="Save your own words. Skills you are learning remain separate from skills you have used professionally."
      >
        {editing && (
          <CareerItemEditor
            item={editing === "new" ? undefined : editing}
            onSave={propose}
            pending={pending}
          />
        )}
      </Modal>
      <Modal
        open={!!selected}
        onClose={() => setSelected(null)}
        title="Career item · source & history"
        description="Restoration creates a new version through the same match preview."
      >
        {history.isPending ? (
          <Loading />
        ) : history.error ? (
          <ErrorState error={history.error} retry={() => history.refetch()} />
        ) : (
          <div className="timeline">
            {history.data?.history.map((item, index) => (
              <article className="timeline-entry" key={item.version_id}>
                <div className="row-between">
                  <h3>Version {item.version}</h3>
                  <Tag>{item.status}</Tag>
                </div>
                <p>{item.text}</p>
                <blockquote>{item.source_text}</blockquote>
                <small>
                  Recorded {date(item.recorded_at)} · valid from{" "}
                  {date(item.valid_from ?? item.recorded_at)}
                  {item.valid_to ? ` to ${date(item.valid_to)}` : ""}
                </small>
                <code className="source-reference">
                  {item.source_reference ?? item.version_id}
                </code>
                {index > 0 && (
                  <Button
                    variant="outline"
                    disabled={pending}
                    onClick={() => propose(operationFor(item, "update"))}
                  >
                    Preview restoration
                  </Button>
                )}
                {index === 0 && item.status !== "retracted" && (
                  <Button
                    variant="outline"
                    disabled={pending}
                    onClick={() => propose(operationFor(item, "retract"))}
                  >
                    Preview retirement
                  </Button>
                )}
              </article>
            ))}
          </div>
        )}
      </Modal>
      <Modal
        open={!!deleting}
        onClose={() => setDeleting(null)}
        title="Permanently delete this career item?"
        description="All its versions are removed. Conversation quotations and copied personal snapshots are redacted; the recall index is erased and rebuilt from surviving sources."
      >
        <p>To preserve history, use retirement in the timeline instead.</p>
        <div className="dialog-actions">
          <Button variant="outline" onClick={() => setDeleting(null)}>
            Keep item
          </Button>
          <Button
            variant="destructive"
            disabled={remove.isPending}
            onClick={() => remove.mutate()}
          >
            Delete memory item
          </Button>
        </div>
      </Modal>
    </section>
  );
}

function CareerItemEditor({
  item,
  onSave,
  pending,
}: {
  item?: CareerItem;
  onSave: (item: CareerItemInput) => void;
  pending: boolean;
}) {
  const [kind, setKind] = useState<CareerItemInput["kind"]>(
    item?.kind ?? "project",
  );
  const [title, setTitle] = useState(item?.title ?? "");
  const [text, setText] = useState(item?.text ?? "");
  const [terms, setTerms] = useState(item?.terms.join(", ") ?? "");
  const [claim, setClaim] = useState<CareerItemInput["claim_type"]>(
    item?.claim_type ?? "context",
  );
  const [hard, setHard] = useState(item?.constraint_type === "hard");
  const [target, setTarget] = useState<CareerItemInput["target"]>(
    item?.target ?? "keyword",
  );
  const [until, setUntil] = useState(item?.valid_to?.slice(0, 10) ?? "");
  return (
    <form
      className="form-stack"
      onSubmit={(e) => {
        e.preventDefault();
        onSave({
          id: item?.id,
          kind,
          title: title.trim(),
          text: text.trim(),
          terms: terms
            .split(",")
            .map((v) => v.trim())
            .filter(Boolean),
          claim_type:
            kind === "skill"
              ? claim
              : kind === "goal"
                ? "aspiration"
                : "context",
          constraint_type: kind === "avoidance" && hard ? "hard" : "soft",
          target,
          source_type: "user_confirmed",
          source_text: text.trim(),
          source_reference: item?.version_id,
          operation: item ? "update" : "create",
          valid_to: until ? `${until}T23:59:59` : null,
        });
      }}
    >
      <label>
        Item kind
        <select
          value={kind}
          disabled={!!item}
          onChange={(e) => setKind(e.target.value as typeof kind)}
        >
          {kinds.map((value) => (
            <option key={value} value={value}>
              {label(value)}
            </option>
          ))}
        </select>
      </label>
      <label>
        Title
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          required
          maxLength={150}
        />
      </label>
      <label>
        Your exact statement
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          required
          maxLength={4000}
        />
      </label>
      <label>
        Search terms (comma-separated)
        <VocabularyInput
          value={terms}
          onChange={setTerms}
          maxLength={1500}
          placeholder="python, kubernetes, observability"
        />
      </label>
      {kind === "skill" && (
        <label>
          How this skill relates to you
          <select
            value={claim}
            onChange={(e) => setClaim(e.target.value as typeof claim)}
          >
            <option value="context">Context only</option>
            <option value="experienced">I have used it professionally</option>
            <option value="learning">I am learning it</option>
            <option value="interest">I am interested in it</option>
          </select>
        </label>
      )}
      {kind === "avoidance" && (
        <>
          <label>
            Avoid in
            <select
              value={target}
              onChange={(e) => setTarget(e.target.value as typeof target)}
            >
              <option value="keyword">Job keywords</option>
              <option value="role">Role title</option>
              <option value="skill">Required skills</option>
              <option value="industry">Industry</option>
            </select>
          </label>
          <label className="check-label">
            <input
              type="checkbox"
              checked={hard}
              onChange={(e) => setHard(e.target.checked)}
            />
            Required exclusion (otherwise a bounded ranking preference)
          </label>
        </>
      )}
      <label>
        Temporary until (UTC, optional)
        <input
          type="date"
          value={until}
          onChange={(e) => setUntil(e.target.value)}
        />
      </label>
      <Button
        disabled={
          pending ||
          !title.trim() ||
          !text.trim() ||
          (kind === "avoidance" && !terms.trim())
        }
      >
        Preview career item <ArrowRight size={15} />
      </Button>
    </form>
  );
}
