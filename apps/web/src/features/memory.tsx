"use client";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "motion/react";
import {
  ArrowRight,
  ChevronRight,
  History,
  Info,
  MessageSquare,
  Plus,
  Send,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api } from "@/lib/api";
import type {
  CareerItemInput,
  Change,
  MemoryPreviewHandler,
  Preference,
  Preview,
} from "@/lib/types";
import { date, label, percent } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/dialog";
import { useNotice } from "@/components/providers";
import { Empty, Loading, ErrorState, Kicker, Tag } from "./common";
import { categories, canonical, groups } from "./constants";
import { PreviewPanel } from "./preview";
import { CareerKnowledge, VocabularyInput } from "./memory-knowledge";

export function Memory({
  prefs,
  revision,
  onPreview,
  pending,
}: {
  prefs: Preference[];
  revision: number;
  onPreview: MemoryPreviewHandler;
  pending: boolean;
}) {
  const notice = useNotice(),
    client = useQueryClient();
  const [text, setText] = useState(""),
    [clarification, setClarification] = useState(""),
    [selected, setSelected] = useState<Preference | null>(null),
    [editing, setEditing] = useState<Preference | "new" | null>(null),
    [deleting, setDeleting] = useState<Preference | null>(null),
    [restoring, setRestoring] = useState<Preview | null>(null);
  const extraction = useMutation({
    mutationFn: () =>
      api<{
        preferences: Change[];
        items: CareerItemInput[];
        issues: string[];
        clarification: string | null;
        mode: string;
      }>("/conversations/messages", "POST", { text }),
    onSuccess: (data) => {
      setClarification(
        [data.clarification, ...data.issues].filter(Boolean).join(" "),
      );
      if (
        (data.preferences.length || data.items.length) &&
        !data.clarification
      ) {
        onPreview(data.preferences, undefined, data.items);
        setText("");
      }
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const history = useQuery({
    queryKey: ["history", selected?.id],
    queryFn: () =>
      api<{ history: Preference[] }>(`/preferences/${selected?.id}/history`),
    enabled: !!selected,
  });
  const remove = useMutation({
    mutationFn: () =>
      api(
        `/preferences/${deleting?.id}?expected_revision=${revision}`,
        "DELETE",
      ),
    onSuccess: () => {
      setDeleting(null);
      client.invalidateQueries();
      notice(
        "Preference and its sources deleted. Copied personal snapshots were redacted.",
      );
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const restore = useMutation({
    mutationFn: (version: Preference) =>
      api<Preview>(`/preferences/${selected?.id}/restore`, "POST", {
        version_id: version.version_id,
        expected_revision: revision,
      }),
    onSuccess: (data) => {
      setSelected(null);
      setRestoring(data);
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const restoreCommit = useMutation({
    mutationFn: () => api(`/matches/preview/${restoring?.id}/commit`, "POST"),
    onSuccess: () => {
      setRestoring(null);
      client.invalidateQueries();
      notice("Restored as a new version. Earlier history is preserved.");
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const restoreCancel = useMutation({
    mutationFn: () => api(`/matches/preview/${restoring?.id}`, "DELETE"),
    onSuccess: () => setRestoring(null),
    onError: (e: Error) => notice(e.message, true),
  });
  return (
    <>
      <div className="page-header compact">
        <div>
          <Kicker>CONTEXT THAT KEEPS UP</Kicker>
          <h1>Your career, remembered.</h1>
          <p>See what we understand. Change what no longer fits.</p>
        </div>
        <Button variant="outline" onClick={() => setEditing("new")}>
          <Plus size={15} />
          Add preference
        </Button>
      </div>
      <section className="conversation-box">
        <div className="conversation-title">
          <span className="spark-mark">
            <Sparkles size={18} />
          </span>
          <div>
            <h2>What’s changed for you?</h2>
            <p>
              Deterministic demo extraction · Every update is previewed before
              saving
            </p>
          </div>
          <Tag>Revision {revision}</Tag>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            extraction.mutate();
          }}
        >
          <label className="sr-only" htmlFor="career-message">
            Career instruction
          </label>
          <textarea
            id="career-message"
            placeholder="I want paid Applied AI roles at early-stage startups and remote work only…"
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={4000}
            required
          />
          <div className="composer-bottom">
            <div className="quick-prompts">
              <button type="button" onClick={() => setText(canonical)}>
                Start with the demo profile
              </button>
              <button
                type="button"
                onClick={() =>
                  setText("I am now open to remote or Bengaluru roles.")
                }
              >
                Open to Bengaluru
              </button>
            </div>
            <Button
              size="sm"
              disabled={pending || extraction.isPending || !text.trim()}
            >
              {extraction.isPending ? "Extracting…" : "Preview update"}
              <Send size={14} />
            </Button>
          </div>
        </form>
        {clarification && (
          <div className="inline-info" role="status">
            <Info size={16} />
            {clarification}
          </div>
        )}
      </section>
      <CareerKnowledge
        revision={revision}
        onPreview={onPreview}
        pending={pending}
      />
      <div className="section-heading memory-heading">
        <div>
          <h2>
            Your active memory <span className="count">{prefs.length}</span>
          </h2>
          <p>
            Hard constraints filter opportunities. Soft preferences shape their
            order.
          </p>
        </div>
        <span className="quiet">Valid now · Known now</span>
      </div>
      {prefs.length === 0 && (
        <Empty
          title="Your next chapter starts here"
          text="Tell us what you want, or load the canonical scenario in Settings. No preferences have been assumed."
        />
      )}
      <div className="memory-grid">
        {groups.map((group) => {
          const items = prefs.filter((p) => group.keys.includes(p.category));
          return items.length ? (
            <section className="memory-group" key={group.name}>
              <h3>
                {group.name}
                <span>{items.length}</span>
              </h3>
              {items.map((p) => (
                <motion.article layout className="preference-card" key={p.id}>
                  <div className="row-between">
                    <span className="eyebrow">{label(p.category)}</span>
                    <Tag hard={p.constraint_type === "hard"}>
                      {p.constraint_type === "hard" ? "Required" : "Preferred"}
                    </Tag>
                  </div>
                  <h4>
                    {p.category === "compensation"
                      ? `₹${Number(p.value[0]).toLocaleString("en-IN")} minimum / year`
                      : p.value.map(label).join(" · ")}
                  </h4>
                  <button
                    className="source-line"
                    onClick={() => setSelected(p)}
                  >
                    <MessageSquare size={13} />
                    <span>“{p.source_text}”</span>
                    <ChevronRight size={13} />
                  </button>
                  <div className="preference-bottom">
                    <small>
                      v{p.version} · {date(p.recorded_at)} ·{" "}
                      {p.source_type === "inferred"
                        ? `Inferred · ${percent(p.confidence)} confidence`
                        : "Explicit source"}
                      {p.valid_to ? ` · Until ${date(p.valid_to)}` : ""}
                    </small>
                    <div>
                      <button
                        onClick={() => setEditing(p)}
                        aria-label={`Edit ${label(p.category)}`}
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => setSelected(p)}
                        aria-label={`History of ${label(p.category)}`}
                      >
                        <History size={14} />
                      </button>
                      <button
                        onClick={() => setDeleting(p)}
                        aria-label={`Delete ${label(p.category)}`}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>
                </motion.article>
              ))}
            </section>
          ) : null;
        })}
      </div>
      <Modal
        open={!!editing}
        onClose={() => setEditing(null)}
        title={
          editing === "new"
            ? "Add a career preference"
            : "Correct a remembered preference"
        }
        description="Values are comma-separated. Compensation is an annual INR integer. You will preview the match impact before saving."
      >
        {editing && (
          <PreferenceEditor
            preference={editing === "new" ? undefined : editing}
            onSave={(change) => {
              setEditing(null);
              onPreview([change]);
            }}
          />
        )}
      </Modal>
      <Modal
        open={!!selected}
        onClose={() => setSelected(null)}
        title={
          selected
            ? `${label(selected.category)} · Timeline`
            : "Memory timeline"
        }
        description="Transaction time records when we learned it. Valid time records when it applies."
      >
        {history.isPending ? (
          <Loading />
        ) : history.error ? (
          <ErrorState error={history.error} retry={() => history.refetch()} />
        ) : (
          <div className="timeline">
            {history.data?.history.map((p, i, versions) => (
              <div className="timeline-entry" key={p.version_id}>
                <span
                  className={i === 0 ? "timeline-dot current" : "timeline-dot"}
                />
                <div className="row-between">
                  <h3>Version {p.version}</h3>
                  <Tag>{p.status}</Tag>
                </div>
                <h4>{p.value.map(label).join(" · ")}</h4>
                {versions[i + 1] && (
                  <p className="difference">
                    {versions[i + 1].value.join(", ")} → {p.value.join(", ")}
                  </p>
                )}
                <blockquote>{p.source_text}</blockquote>
                <small>
                  Recorded {date(p.recorded_at)} · Valid from{" "}
                  {date(p.valid_from)}
                  {p.valid_to ? ` to ${date(p.valid_to)}` : " onward"}
                </small>
                {i > 0 && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => restore.mutate(p)}
                    disabled={restore.isPending}
                  >
                    Preview restoring this value
                  </Button>
                )}
              </div>
            ))}
          </div>
        )}
      </Modal>
      <Modal
        open={!!deleting}
        onClose={() => setDeleting(null)}
        title="Delete this preference and its sources?"
        description="This privacy action removes every version of this preference. Conversation text and copied recommendation snapshots are redacted to remove retained personal values."
      >
        <p>Ordinary edits preserve history. This deletion cannot be undone.</p>
        <div className="dialog-actions">
          <Button variant="outline" onClick={() => setDeleting(null)}>
            Keep preference
          </Button>
          <Button
            variant="destructive"
            onClick={() => remove.mutate()}
            disabled={remove.isPending}
          >
            Delete preference
          </Button>
        </div>
      </Modal>
      <Modal
        open={!!restoring}
        onClose={() => restoreCancel.mutate()}
        title="Preview restoring an earlier value"
        wide
      >
        {restoring && (
          <PreviewPanel
            preview={restoring}
            commit={() => restoreCommit.mutate()}
            cancel={() => restoreCancel.mutate()}
            pending={restoreCommit.isPending || restoreCancel.isPending}
          />
        )}
      </Modal>
    </>
  );
}

export function PreferenceEditor({
  preference,
  onSave,
  allowHard = true,
}: {
  preference?: Preference | Change;
  onSave: (c: Change) => void;
  allowHard?: boolean;
}) {
  const [category, setCategory] = useState(
      preference?.category ?? "work_location",
    ),
    [value, setValue] = useState(preference?.value.join(", ") ?? ""),
    [hard, setHard] = useState(preference?.constraint_type === "hard"),
    [until, setUntil] = useState(preference?.valid_to?.slice(0, 10) ?? ""),
    [operation, setOperation] = useState<"replace" | "add" | "remove">(
      "replace",
    );
  return (
    <form
      className="form-stack"
      onSubmit={(e) => {
        e.preventDefault();
        onSave({
          category,
          operation,
          value: value
            .split(",")
            .map((v) => v.trim())
            .filter(Boolean),
          constraint_type: hard && allowHard ? "hard" : "soft",
          source_type: "user_confirmed",
          source_text: `User correction: ${label(category)} = ${value}`,
          valid_to: until ? `${until}T23:59:59` : null,
        });
      }}
    >
      <label>
        Category
        <select
          value={category}
          disabled={!!preference}
          onChange={(e) => setCategory(e.target.value)}
        >
          {categories.map((c) => (
            <option key={c} value={c}>
              {label(c)}
            </option>
          ))}
        </select>
      </label>
      <label>
        Update operation
        <select
          value={operation}
          onChange={(e) => setOperation(e.target.value as typeof operation)}
        >
          <option value="replace">Replace saved values</option>
          <option value="add">Add to saved values</option>
          <option value="remove">Remove these saved values</option>
        </select>
      </label>
      <p className="quiet">
        Adding and removing preserve the saved constraint strength. Use replace
        to change its strength.
      </p>
      <label>
        Values
        <VocabularyInput
          kind={
            (
              {
                work_location: "location",
                preferred_roles: "role",
                technical_interests: "skill",
                responsibilities: "responsibility",
              } as Record<string, string>
            )[category]
          }
          required
          value={value}
          onChange={setValue}
          placeholder="remote, bengaluru"
          maxLength={1500}
        />
      </label>
      {allowHard ? (
        <label className="check-label">
          <input
            type="checkbox"
            checked={hard}
            onChange={(e) => setHard(e.target.checked)}
          />
          Required — exclude opportunities that cannot verify this constraint
        </label>
      ) : (
        <Tag>Soft preference</Tag>
      )}
      <label>
        Temporary until (optional)
        <input
          type="date"
          value={until}
          onChange={(e) => setUntil(e.target.value)}
        />
      </label>
      <Button type="submit">
        Preview impact <ArrowRight size={15} />
      </Button>
    </form>
  );
}
