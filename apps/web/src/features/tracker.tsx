"use client";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowUpRight,
  Clock3,
  LayoutGrid,
  List,
  Plus,
  Search,
} from "lucide-react";
import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  useDraggable,
  useDroppable,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import { CSS } from "@dnd-kit/utilities";
import { api } from "@/lib/api";
import type { AppDetail, AppRecord } from "@/lib/types";
import { date, label } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/dialog";
import { useNotice } from "@/components/providers";
import {
  Empty,
  Loading,
  ErrorState,
  Kicker,
  Tag,
  CompanyMark,
  Evidence,
} from "./common";
import { stages, reasons } from "./constants";
import { DemoHiringInbox, FollowUpPanel } from "./follow-ups";

export function Tracker() {
  const client = useQueryClient(),
    notice = useNotice(),
    [view, setView] = useState("board"),
    [search, setSearch] = useState(""),
    [filter, setFilter] = useState(""),
    [archived, setArchived] = useState(false),
    [selected, setSelected] = useState<string | null>(null),
    [manual, setManual] = useState(false),
    [inbox, setInbox] = useState(false),
    [rejection, setRejection] = useState<{
      app: AppRecord;
      status: string;
    } | null>(null);
  const applications = useQuery({
    queryKey: ["applications"],
    queryFn: () => api<{ applications: AppRecord[] }>("/applications"),
  });
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor),
  );
  type Move = {
    app: AppRecord;
    status: string;
    reason?: string;
    actor?: string;
    correction?: boolean;
  };
  const move = useMutation({
    mutationFn: ({
      app,
      status,
      reason,
      actor = "unknown",
      correction = false,
    }: Move) =>
      api<AppRecord>(`/applications/${app.id}/transition`, "POST", {
        new_status: status,
        expected_version: app.version,
        idempotency_key: crypto.randomUUID(),
        correction,
        reason,
        actor,
      }),
    onMutate: async ({ app, status }) => {
      await client.cancelQueries({ queryKey: ["applications"] });
      const previous = client.getQueryData<{ applications: AppRecord[] }>([
        "applications",
      ]);
      client.setQueryData(["applications"], {
        applications:
          previous?.applications.map((a) =>
            a.id === app.id ? { ...a, status } : a,
          ) ?? [],
      });
      return { previous };
    },
    onError: (e: Error, _, context) => {
      client.setQueryData(["applications"], context?.previous);
      notice(e.message, true);
    },
    onSuccess: () => {
      notice("Application updated. A new event was added to its history.");
      setRejection(null);
    },
    onSettled: () => {
      client.invalidateQueries({ queryKey: ["applications"] });
      client.invalidateQueries({ queryKey: ["app-detail"] });
      client.invalidateQueries({ queryKey: ["insights"] });
      client.invalidateQueries({ queryKey: ["suggestions"] });
    },
  });
  function requestMove(app: AppRecord, status: string) {
    if (status === app.status) return;
    if (["rejected", "withdrawn"].includes(status))
      setRejection({ app, status });
    else move.mutate({ app, status });
  }
  function dropped(event: DragEndEvent) {
    const app = applications.data?.applications.find(
      (a) => a.id === event.active.id,
    );
    if (app && event.over) requestMove(app, String(event.over.id));
  }
  const items =
    applications.data?.applications.filter(
      (a) =>
        (archived || !a.archived) &&
        (!filter || a.status === filter) &&
        `${a.job.title} ${a.job.company}`
          .toLowerCase()
          .includes(search.toLowerCase()),
    ) ?? [];
  return (
    <>
      <div className="page-header compact">
        <div>
          <Kicker>EVERY OPPORTUNITY, ONE PLACE</Kicker>
          <h1>Your next move, in motion.</h1>
          <p>A thoughtful pipeline. A complete history. A learning loop.</p>
        </div>
        <div className="row gap">
          <Button variant="outline" onClick={() => setInbox(true)}>
            Demo hiring-team inbox
          </Button>
          <Button onClick={() => setManual(true)}>
            <Plus size={15} />
            Add opportunity
          </Button>
        </div>
      </div>
      <div className="tracker-toolbar">
        <div className="input-search">
          <Search size={16} />
          <label className="sr-only" htmlFor="application-search">
            Search applications
          </label>
          <input
            id="application-search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Find an opportunity…"
          />
        </div>
        <label className="sr-only" htmlFor="stage-filter">
          Filter stage
        </label>
        <select
          id="stage-filter"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option value="">All stages</option>
          {stages.map((s) => (
            <option key={s} value={s}>
              {label(s)}
            </option>
          ))}
        </select>
        <label className="check-label compact-check">
          <input
            type="checkbox"
            checked={archived}
            onChange={(e) => setArchived(e.target.checked)}
          />
          Show archived
        </label>
        <div className="segmented">
          <button
            aria-label="Board view"
            aria-pressed={view === "board"}
            className={view === "board" ? "selected" : ""}
            onClick={() => setView("board")}
          >
            <LayoutGrid size={15} />
          </button>
          <button
            aria-label="Table view"
            aria-pressed={view === "table"}
            className={view === "table" ? "selected" : ""}
            onClick={() => setView("table")}
          >
            <List size={16} />
          </button>
        </div>
      </div>
      {applications.isPending ? (
        <Loading />
      ) : applications.error ? (
        <ErrorState
          error={applications.error}
          retry={() => applications.refetch()}
        />
      ) : view === "board" ? (
        <DndContext sensors={sensors} onDragEnd={dropped}>
          <div className="kanban" aria-label="Application pipeline">
            {stages
              .filter((s) => !filter || s === filter)
              .map((stage) => (
                <KanbanColumn
                  stage={stage}
                  key={stage}
                  items={items.filter((a) => a.status === stage)}
                  select={setSelected}
                />
              ))}
          </div>
          <p className="fine-print">
            Drag cards between valid stages. For keyboard controls, open a card
            and use the stage selector. Reopening and undo use an explicit
            correction.
          </p>
        </DndContext>
      ) : (
        <div className="panel table-scroll">
          <table>
            <thead>
              <tr>
                <th>Opportunity</th>
                <th>Stage</th>
                <th>Location</th>
                <th>Follow-up</th>
                <th>Saved</th>
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id}>
                  <td>
                    <button
                      className="table-job"
                      onClick={() => setSelected(a.id)}
                    >
                      {a.job.title}
                    </button>
                    <small>
                      {a.job.company} ·{" "}
                      {a.job.synthetic ? "Synthetic" : "Manual entry"}
                    </small>
                  </td>
                  <td>
                    <Tag>{label(a.status)}</Tag>
                  </td>
                  <td>
                    {a.job.work_mode === "remote"
                      ? "Remote"
                      : label(a.job.location ?? "Unknown")}
                  </td>
                  <td>{date(a.details.follow_up)}</td>
                  <td>{date(a.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!items.length && (
            <Empty
              title="No opportunities here yet"
              text="Save a match or add a manual opportunity to start tracking."
            />
          )}
        </div>
      )}
      <Modal
        open={!!selected}
        onClose={() => setSelected(null)}
        title="Opportunity details"
        description="Your original recommendation stays attached as your career preferences evolve."
      >
        {selected && (
          <ApplicationDrawer
            id={selected}
            onMove={requestMove}
            onCorrect={(app, status) =>
              move.mutate({
                app,
                status,
                correction: true,
                reason: "User requested correction or undo",
              })
            }
            pending={move.isPending}
          />
        )}
      </Modal>
      <Modal
        open={manual}
        onClose={() => setManual(false)}
        title="Add an opportunity"
        description="Manual entries are user-provided and do not represent verified jobs."
      >
        <ManualForm
          done={() => {
            setManual(false);
            client.invalidateQueries({ queryKey: ["applications"] });
          }}
        />
      </Modal>
      <Modal
        open={!!rejection}
        onClose={() => setRejection(null)}
        title="What didn’t fit?"
        description="Optional feedback. Employer rejection never becomes a candidate preference."
      >
        {rejection && (
          <RejectionForm
            pending={move.isPending}
            onSave={(reason, actor) =>
              move.mutate({ ...rejection, reason, actor })
            }
          />
        )}
      </Modal>
      <Modal
        open={inbox}
        onClose={() => setInbox(false)}
        title="Demo hiring-team inbox"
        description="A synthetic two-sided workflow. No real employer is contacted."
        wide
      >
        <DemoHiringInbox />
      </Modal>
    </>
  );
}

export function KanbanColumn({
  stage,
  items,
  select,
}: {
  stage: string;
  items: AppRecord[];
  select: (id: string) => void;
}) {
  const { setNodeRef, isOver } = useDroppable({ id: stage });
  return (
    <section
      className={`kanban-column ${isOver ? "drag-over" : ""}`}
      ref={setNodeRef}
    >
      <h2>
        <span className={`stage-dot stage-${stage}`} />
        {label(stage)}
        <span className="count">{items.length}</span>
      </h2>
      <div className="kanban-items">
        {items.map((a) => (
          <KanbanCard key={a.id} app={a} select={select} />
        ))}
        {!items.length && <div className="kanban-empty">No opportunities</div>}
      </div>
    </section>
  );
}

export function KanbanCard({
  app,
  select,
}: {
  app: AppRecord;
  select: (id: string) => void;
}) {
  const { attributes, listeners, setNodeRef, transform, isDragging } =
    useDraggable({ id: app.id });
  return (
    <article
      ref={setNodeRef}
      style={{
        transform: CSS.Translate.toString(transform),
        opacity: isDragging ? 0.5 : 1,
        zIndex: isDragging ? 2 : 0,
      }}
      className="kanban-card"
    >
      <div className="kanban-card-top">
        <CompanyMark name={app.job.company} />
        <button
          {...attributes}
          {...listeners}
          className="drag-handle"
          aria-label={`Drag ${app.job.title}`}
        >
          ⠿
        </button>
      </div>
      <button className="kanban-title" onClick={() => select(app.id)}>
        {app.job.title}
      </button>
      <small>{app.job.company}</small>
      <span className="kanban-location">
        {app.job.work_mode === "remote"
          ? "Remote"
          : label(app.job.location ?? "Unknown")}
      </span>
      <div className="kanban-card-footer">
        <span>{app.job.synthetic ? "Synthetic" : "Manual"}</span>
        {app.details.follow_up && (
          <span>
            <Clock3 size={12} />
            {date(app.details.follow_up)}
          </span>
        )}
        <button
          onClick={() => select(app.id)}
          aria-label={`Details for ${app.job.title}`}
        >
          <ArrowUpRight size={14} />
        </button>
      </div>
    </article>
  );
}

export function ManualForm({ done }: { done: () => void }) {
  const notice = useNotice(),
    [title, setTitle] = useState(""),
    [company, setCompany] = useState(""),
    [description, setDescription] = useState("");
  const save = useMutation({
    mutationFn: () =>
      api("/applications", "POST", { title, company, description }),
    onSuccess: () => {
      notice("Manual opportunity added.");
      done();
    },
    onError: (e: Error) => notice(e.message, true),
  });
  return (
    <form
      className="form-stack"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <label>
        Job title
        <input
          required
          maxLength={150}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
      </label>
      <label>
        Company
        <input
          required
          maxLength={150}
          value={company}
          onChange={(e) => setCompany(e.target.value)}
        />
      </label>
      <label>
        Description
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          maxLength={4000}
        />
      </label>
      <Button disabled={save.isPending}>Save opportunity</Button>
    </form>
  );
}

export function RejectionForm({
  onSave,
  pending,
}: {
  onSave: (reason: string | undefined, actor: string) => void;
  pending: boolean;
}) {
  const [reason, setReason] = useState(""),
    [actor, setActor] = useState("candidate");
  return (
    <form
      className="form-stack"
      onSubmit={(e) => {
        e.preventDefault();
        onSave(reason || undefined, actor);
      }}
    >
      <label>
        Who made the decision?
        <select value={actor} onChange={(e) => setActor(e.target.value)}>
          <option value="candidate">I declined the opportunity</option>
          <option value="employer">The employer rejected me</option>
          <option value="unknown">Unknown / prefer not to say</option>
        </select>
      </label>
      <label>
        Reason (optional)
        <select value={reason} onChange={(e) => setReason(e.target.value)}>
          <option value="">No reason recorded</option>
          {reasons.map((r) => (
            <option value={r} key={r}>
              {label(r)}
            </option>
          ))}
        </select>
      </label>
      <p className="fine-print">
        One outcome never creates a lasting preference. Repeated candidate
        signals may produce a suggestion for you to review.
      </p>
      <Button disabled={pending}>Record outcome</Button>
    </form>
  );
}

export function ApplicationDrawer({
  id,
  onMove,
  onCorrect,
  pending,
}: {
  id: string;
  onMove: (a: AppRecord, s: string) => void;
  onCorrect: (a: AppRecord, s: string) => void;
  pending: boolean;
}) {
  const query = useQuery({
    queryKey: ["app-detail", id],
    queryFn: () => api<AppDetail>(`/applications/${id}`),
  });
  const client = useQueryClient(),
    notice = useNotice(),
    [note, setNote] = useState(""),
    [kind, setKind] = useState("note");
  const patch = useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      api(`/applications/${id}`, "PATCH", {
        ...data,
        expected_version: query.data?.version,
      }),
    onSuccess: () => {
      setNote("");
      client.invalidateQueries({ queryKey: ["app-detail", id] });
      client.invalidateQueries({ queryKey: ["applications"] });
      notice("Application details saved.");
    },
    onError: (e: Error) => notice(e.message, true),
  });
  if (query.isPending) return <Loading />;
  if (query.error)
    return <ErrorState error={query.error} retry={() => query.refetch()} />;
  const app = query.data!;
  return (
    <div className="app-drawer">
      <div className="detail-job">
        <CompanyMark name={app.job.company} />
        <div>
          <h2>{app.job.title}</h2>
          <p>
            {app.job.company} ·{" "}
            {app.job.synthetic ? "Synthetic" : "Manual entry"}
          </p>
        </div>
      </div>
      <p>{app.job.description}</p>
      <div className="drawer-stage">
        <label>
          Application stage
          <select
            aria-label="Application stage"
            value={app.status}
            disabled={pending}
            onChange={(e) => onMove(app, e.target.value)}
          >
            {stages.map((s) => (
              <option key={s} value={s}>
                {label(s)}
              </option>
            ))}
          </select>
        </label>
        <Tag>v{app.version}</Tag>
      </div>
      <details>
        <summary>Correct, reopen or undo a stage</summary>
        <p className="fine-print">
          Corrections append a new event; they do not erase earlier outcomes.
        </p>
        <div className="row gap">
          <select
            id="correction-stage"
            aria-label="Correction stage"
            defaultValue="saved"
          >
            {stages.map((s) => (
              <option key={s} value={s}>
                {label(s)}
              </option>
            ))}
          </select>
          <Button
            variant="outline"
            size="sm"
            disabled={pending}
            onClick={() => {
              const element = document.getElementById(
                "correction-stage",
              ) as HTMLSelectElement;
              onCorrect(app, element.value);
            }}
          >
            Record correction
          </Button>
        </div>
      </details>
      <FollowUpPanel key={id} applicationId={id} />
      <form
        className="form-stack detail-form"
        key={`${id}-${app.version}`}
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          patch.mutate({
            follow_up: f.get("follow_up") || null,
            deadline: f.get("deadline") || null,
            resume_version: f.get("resume_version") || null,
          });
        }}
      >
        <div className="form-columns">
          <label>
            Follow-up date
            <input
              name="follow_up"
              type="date"
              defaultValue={app.details.follow_up?.slice(0, 10)}
            />
          </label>
          <label>
            Deadline
            <input
              name="deadline"
              type="date"
              defaultValue={app.details.deadline?.slice(0, 10)}
            />
          </label>
        </div>
        <label>
          Resume version
          <input
            name="resume_version"
            defaultValue={app.details.resume_version}
            placeholder="e.g. applied-ai-v2.pdf"
            maxLength={100}
          />
        </label>
        <Button variant="outline" size="sm" disabled={patch.isPending}>
          Save details
        </Button>
      </form>
      <section>
        <h3>Notes & interview rounds</h3>
        <form
          className="form-stack"
          onSubmit={(e) => {
            e.preventDefault();
            patch.mutate({ note, note_kind: kind });
          }}
        >
          <textarea
            aria-label="Application note"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="What did you learn about the role?"
            required
            maxLength={4000}
          />
          <div className="row-between">
            <select
              aria-label="Note type"
              value={kind}
              onChange={(e) => setKind(e.target.value)}
            >
              <option value="note">General note</option>
              <option value="interview">Interview round</option>
            </select>
            <Button variant="outline" size="sm" disabled={patch.isPending}>
              Add note
            </Button>
          </div>
        </form>
        {app.notes.map((n) => (
          <div className="note" key={n.id}>
            <small>
              {label(n.kind)} · {date(n.created_at)}
            </small>
            <p>{n.text}</p>
          </div>
        ))}
      </section>
      <details>
        <summary>
          Original match · Memory revision {app.original_match.revision ?? "—"}
        </summary>
        <Evidence explanation={app.original_match.explanation} />
        <div className="chip-wrap">
          {app.original_match.preferences?.map((p) => (
            <Tag key={p.category}>
              {label(p.category)}: {p.value.join(", ")} · v{p.version}
            </Tag>
          ))}
        </div>
      </details>
      <details>
        <summary>Current compatibility</summary>
        {app.current_assessment.results?.[0] ? (
          <Evidence
            explanation={app.current_assessment.results[0].explanation}
          />
        ) : (
          <p>
            {app.current_assessment.message ??
              app.current_assessment.excluded?.[0]?.reasons.join(", ") ??
              app.current_assessment.needs_verification?.[0]?.reasons.join(
                ", ",
              ) ??
              "No verified eligible assessment."}
          </p>
        )}
      </details>
      <section>
        <h3>Application history</h3>
        <div className="event-list">
          {app.events.map((e) => (
            <div key={e.id}>
              <span className="event-dot" />
              <div>
                <strong>
                  {e.event_type === "created"
                    ? "Saved opportunity"
                    : `${label(e.previous_status ?? "")} → ${label(e.new_status)}`}
                </strong>
                <small>
                  {label(e.event_type)} · v{e.version} · {date(e.created_at)} ·{" "}
                  {e.source}
                </small>
                {e.reason && <p>{label(e.reason)}</p>}
              </div>
            </div>
          ))}
        </div>
      </section>
      <Button
        variant="outline"
        onClick={() => patch.mutate({ archived: !app.archived })}
        disabled={patch.isPending}
      >
        {app.archived ? "Unarchive opportunity" : "Archive opportunity"}
      </Button>
    </div>
  );
}
