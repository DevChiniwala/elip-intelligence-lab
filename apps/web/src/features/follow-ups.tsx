"use client";

import { useState } from "react";
import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { CalendarClock, Check, RefreshCw, Send } from "lucide-react";
import { api } from "@/lib/api";
import { ApiError } from "@/lib/api-error";
import {
  interviewTime,
  interviewUtc,
  interviewZone,
  localDateInput,
} from "@/lib/interview-time";
import type {
  FollowUpRequest,
  FollowUpState,
  InterviewMeeting,
} from "@/lib/types";
import { label } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { useNotice } from "@/components/providers";
import { Empty, ErrorState, Loading, Tag } from "./common";

type RequestDraft = {
  previous_meeting_id: string;
  proposed_start_at: string;
  duration_minutes: number;
  message: string;
  expected_application_version: number;
  idempotency_key: string;
  deliveryMode: "success" | "temporary_failure";
};

function useRefreshFollowUps() {
  const client = useQueryClient();
  return () => {
    for (const key of [
      "follow-ups",
      "follow-up-inbox",
      "applications",
      "app-detail",
    ])
      client.invalidateQueries({ queryKey: [key] });
  };
}

async function deliverRequest(
  row: FollowUpRequest,
  outcome: RequestDraft["deliveryMode"] = "success",
) {
  const key = `elip-follow-up-delivery:${row.id}`;
  const saved = sessionStorage.getItem(key);
  const operation: {
    idempotency_key: string;
    outcome: RequestDraft["deliveryMode"];
  } = saved
    ? JSON.parse(saved)
    : { idempotency_key: crypto.randomUUID(), outcome };
  sessionStorage.setItem(key, JSON.stringify(operation));
  // A previous response may have been lost after durable inbox delivery.
  const current = await api<FollowUpRequest>(`/follow-up-requests/${row.id}`);
  if (current.delivery.status === "delivered" || current.status !== "pending") {
    sessionStorage.removeItem(key);
    return current;
  }
  const result = await api<FollowUpRequest>(
    `/demo/follow-up-requests/${row.id}/delivery`,
    "POST",
    { ...operation, expected_version: current.delivery.version },
  );
  sessionStorage.removeItem(key);
  return result;
}

export function FollowUpPanel({ applicationId }: { applicationId: string }) {
  const refresh = useRefreshFollowUps(),
    notice = useNotice();
  const storageKey = `elip-follow-up-request:${applicationId}`;
  const [draft, setDraft] = useState<RequestDraft | null>(() => {
    if (typeof window === "undefined") return null;
    const stored = sessionStorage.getItem(storageKey);
    if (!stored) return null;
    try {
      return JSON.parse(stored);
    } catch {
      sessionStorage.removeItem(storageKey);
      return null;
    }
  });
  const [start, setStart] = useState(() =>
    localDateInput(new Date(Date.now() + 2 * 86400000)),
  );
  const [duration, setDuration] = useState(30);
  const [message, setMessage] = useState("");
  const [deliveryMode, setDeliveryMode] =
    useState<RequestDraft["deliveryMode"]>("success");
  const [recording, setRecording] = useState(false);
  const [problem, setProblem] = useState("");
  const [recovered, setRecovered] = useState("");
  const state = useInfiniteQuery({
    queryKey: ["follow-ups", applicationId],
    initialPageParam: "",
    queryFn: ({ pageParam }) =>
      api<FollowUpState>(
        `/applications/${applicationId}/follow-ups${pageParam ? `?before=${pageParam}` : ""}`,
      ),
    getNextPageParam: (last) => last.next_cursor ?? undefined,
    select: (data) => ({
      ...data.pages[0],
      requests: data.pages.flatMap((page) => page.requests),
    }),
  });
  const clearDraft = () => {
    sessionStorage.removeItem(storageKey);
    setDraft(null);
  };
  const delivery = useMutation({
    mutationFn: ({
      row,
      outcome,
    }: {
      row: FollowUpRequest;
      outcome?: RequestDraft["deliveryMode"];
    }) => deliverRequest(row, outcome),
    onSuccess: (row) => {
      refresh();
      notice(
        row.delivery.status === "delivered"
          ? "Request delivered to the demo hiring-team inbox."
          : "Request is saved. Simulated delivery failed; retry delivery on this request.",
        row.delivery.status === "failed",
      );
    },
    onError: (e: Error) => {
      refresh();
      setProblem(
        `The request remains saved. Refresh its delivery status before retrying. ${e.message}`,
      );
    },
  });
  const lookup = useMutation({
    mutationFn: () =>
      api<FollowUpRequest>(
        `/applications/${applicationId}/follow-up-requests/by-key/${draft!.idempotency_key}`,
      ),
    onSuccess: () => {
      clearDraft();
      setProblem("");
      setRecovered(
        "The original request was found. No duplicate request was created.",
      );
      refresh();
    },
    onError: (e: Error) => {
      setProblem(
        `No saved operation could be confirmed. Retry the same request or check again. ${e.message}`,
      );
      refresh();
    },
  });
  const send = useMutation({
    mutationFn: async (operation: RequestDraft) => {
      let result: FollowUpRequest;
      try {
        result = await api<FollowUpRequest>(
          `/applications/${applicationId}/follow-up-requests/by-key/${operation.idempotency_key}`,
        );
        return { row: result, recovered: true, matching: true };
      } catch (error) {
        if (!(error instanceof ApiError) || error.status !== 404) throw error;
      }
      const { deliveryMode: _mode, ...body } = operation;
      void _mode;
      try {
        result = await api<FollowUpRequest>(
          `/applications/${applicationId}/follow-up-requests`,
          "POST",
          {
            ...body,
            expected_application_version: state.data!.application_version,
          },
        );
        return { row: result, recovered: false, matching: true };
      } catch (error) {
        // Check the original operation before treating a failed response as an unsaved request.
        try {
          const row = await api<FollowUpRequest>(
            `/applications/${applicationId}/follow-up-requests/by-key/${operation.idempotency_key}`,
          );
          return { row, recovered: true, matching: true };
        } catch {
          /* Original failure is shown below. */
        }
        if (
          error instanceof ApiError &&
          error.code === "pending_request_exists" &&
          typeof error.details.request_id === "string"
        )
          return {
            row: await api<FollowUpRequest>(
              `/follow-up-requests/${error.details.request_id}`,
            ),
            recovered: true,
            matching: false,
          };
        throw error;
      }
    },
    onSuccess: ({ row, recovered: wasRecovered, matching }, operation) => {
      clearDraft();
      setMessage("");
      setProblem("");
      setRecovered(
        wasRecovered
          ? "An existing saved request was recovered. No duplicate was created."
          : "",
      );
      refresh();
      if (matching && row.delivery.status === "queued")
        delivery.mutate({ row, outcome: operation.deliveryMode });
      else notice("Saved request found. Inspect its current status below.");
    },
    onError: (e: Error) => {
      refresh();
      if (
        e instanceof ApiError &&
        e.status >= 400 &&
        e.status < 500 &&
        ![
          "application_conflict",
          "integrity_conflict",
          "request_conflict",
        ].includes(e.code)
      )
        clearDraft();
      setProblem(
        `${e.message}${e instanceof ApiError && e.requestId ? ` Reference: ${e.requestId}` : ""} If saving is uncertain, check the original operation before retrying.`,
      );
    },
  });
  const outcome = useMutation({
    mutationFn: ({
      meeting,
      status,
    }: {
      meeting: InterviewMeeting;
      status: string;
    }) =>
      api(`/applications/${applicationId}/meetings/${meeting.id}`, "PATCH", {
        status,
        expected_version: meeting.version,
        idempotency_key: crypto.randomUUID(),
      }),
    onSuccess: () => {
      refresh();
      setProblem("");
      notice("Interview outcome recorded. Earlier meetings remain in history.");
    },
    onError: (e: Error) => {
      setProblem(e.message);
      refresh();
    },
  });
  const cancel = useMutation({
    mutationFn: (row: FollowUpRequest) =>
      api(`/follow-up-requests/${row.id}/cancel`, "POST", {
        expected_version: row.version,
        idempotency_key: crypto.randomUUID(),
      }),
    onSuccess: () => {
      refresh();
      notice("Request cancelled. Its history is preserved.");
    },
    onError: (e: Error) => {
      setProblem(e.message);
      refresh();
    },
  });
  if (state.isPending) return <Loading />;
  if (state.error)
    return <ErrorState error={state.error} retry={() => state.refetch()} />;
  const data = state.data!;
  const busy =
    send.isPending ||
    outcome.isPending ||
    cancel.isPending ||
    delivery.isPending ||
    lookup.isPending;
  let proposed = "";
  try {
    proposed = new Date(interviewUtc(start)).toISOString();
  } catch {
    /* Field error appears on submit. */
  }
  return (
    <section className="follow-up-panel" aria-label="Interviews and follow-ups">
      <div className="section-heading">
        <div>
          <h3>
            <CalendarClock size={16} /> Interviews & follow-ups
          </h3>
          <p>
            Continue after your first interview. Keep every meeting and request
            in history.
          </p>
        </div>
        <Tag>Synthetic workflow</Tag>
      </div>
      <p className="follow-up-disclosure">
        This is an in-app hiring-team simulation. No employer is contacted. Your
        follow-up reminder date is separate.
      </p>
      {problem && (
        <div className="inline-info follow-up-error" role="alert">
          {problem}
        </div>
      )}
      {recovered && (
        <p className="inline-info" role="status">
          {recovered}
        </p>
      )}
      <div className="interview-history">
        {data.meetings.map((meeting, index) => (
          <article className="interview-meeting" key={meeting.id}>
            <div className="row-between">
              <strong>
                {meeting.originating_request_id
                  ? "Follow-up meeting"
                  : "Recorded interview"}
              </strong>
              <Tag>{label(meeting.status)}</Tag>
            </div>
            <p>
              {interviewTime(meeting.starts_at)} –{" "}
              {interviewTime(meeting.ends_at)}
            </p>
            <small>
              {interviewZone()} · {label(meeting.source)} · v{meeting.version}
            </small>
            {meeting.outcome_confirmation_required && (
              <p className="outcome-needed">
                Time passed — confirm the interview outcome.
              </p>
            )}
            {meeting.status === "scheduled" && (
              <div className="follow-up-actions">
                {meeting.outcome_confirmation_required && (
                  <>
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={busy}
                      onClick={() =>
                        outcome.mutate({ meeting, status: "completed" })
                      }
                    >
                      Mark completed
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={busy}
                      onClick={() =>
                        outcome.mutate({ meeting, status: "no_show" })
                      }
                    >
                      Record no-show
                    </Button>
                  </>
                )}
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={busy}
                  onClick={() =>
                    outcome.mutate({ meeting, status: "cancelled" })
                  }
                >
                  Record cancellation
                </Button>
              </div>
            )}
            <span className="sr-only">Meeting {index + 1}</span>
          </article>
        ))}
      </div>
      {!["simulation_only", "application_inactive"].includes(
        data.eligibility.code,
      ) && (
        <button className="text-link" onClick={() => setRecording(!recording)}>
          {recording ? "Close interview form" : "Record an interview"}
        </button>
      )}
      {recording && (
        <RecordInterview
          applicationId={applicationId}
          version={data.application_version}
          done={() => {
            setRecording(false);
            refresh();
          }}
        />
      )}
      <p className="follow-up-eligibility">{data.eligibility.message}</p>
      {draft ? (
        <div className="follow-up-recovery">
          <strong>Unconfirmed request operation</strong>
          <p>
            {interviewTime(draft.proposed_start_at)} · {draft.duration_minutes}{" "}
            minutes
          </p>
          <p>{draft.message}</p>
          <div className="follow-up-actions">
            <Button
              variant="outline"
              size="sm"
              disabled={busy}
              onClick={() => lookup.mutate()}
            >
              Check saved request
            </Button>
            <Button
              size="sm"
              disabled={busy}
              onClick={() => send.mutate(draft)}
            >
              Retry same request
            </Button>
            <Button
              variant="ghost"
              size="sm"
              disabled={busy}
              onClick={() => {
                clearDraft();
                setProblem(
                  "Local draft cleared. Any saved request remains visible below and must be cancelled separately.",
                );
                refresh();
              }}
            >
              Clear local draft
            </Button>
          </div>
        </div>
      ) : (
        data.eligibility.eligible && (
          <form
            className="form-stack follow-up-form"
            onSubmit={(e) => {
              e.preventDefault();
              try {
                const operation: RequestDraft = {
                  previous_meeting_id: data.eligibility.previous_meeting_id!,
                  proposed_start_at: interviewUtc(start),
                  duration_minutes: duration,
                  message,
                  expected_application_version: data.application_version,
                  idempotency_key: crypto.randomUUID(),
                  deliveryMode,
                };
                sessionStorage.setItem(storageKey, JSON.stringify(operation));
                setDraft(operation);
                setRecovered("");
                setProblem("");
                send.mutate(operation);
              } catch (e) {
                setProblem((e as Error).message);
              }
            }}
          >
            <div className="form-columns">
              <label>
                Proposed follow-up time
                <input
                  type="datetime-local"
                  value={start}
                  onChange={(e) => setStart(e.target.value)}
                  required
                />
              </label>
              <label>
                Duration
                <select
                  value={duration}
                  onChange={(e) => setDuration(Number(e.target.value))}
                >
                  {[15, 30, 45, 60, 75, 90, 105, 120].map((minutes) => (
                    <option key={minutes} value={minutes}>
                      {minutes} minutes
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <small>
              {interviewZone()}
              {proposed ? ` · ${proposed} UTC` : " · Choose a valid local time"}
            </small>
            <label>
              Message to the demo hiring team (optional)
              <textarea
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                maxLength={1000}
                placeholder="What would you like to discuss in the next interview?"
              />
            </label>
            <details>
              <summary>Demo delivery controls</summary>
              <label>
                Next delivery attempt
                <select
                  value={deliveryMode}
                  onChange={(e) =>
                    setDeliveryMode(
                      e.target.value as RequestDraft["deliveryMode"],
                    )
                  }
                >
                  <option value="success">Deliver to the demo inbox</option>
                  <option value="temporary_failure">
                    Simulate a temporary delivery failure
                  </option>
                </select>
              </label>
              <small>
                A simulated failure preserves the saved request so you can test
                retry recovery.
              </small>
            </details>
            <Button disabled={busy || !proposed}>
              <Send size={14} />
              {send.isPending ? "Saving request…" : "Request follow-up"}
            </Button>
          </form>
        )
      )}
      <div className="follow-up-requests">
        {data.requests.map((row) => (
          <article key={row.id} className="follow-up-request">
            <div className="row-between">
              <strong>Follow-up request</strong>
              <Tag>{row.status}</Tag>
            </div>
            <p>
              {interviewTime(row.proposed_start_at)} · {row.duration_minutes}{" "}
              minutes
            </p>
            {row.message && <blockquote>{row.message}</blockquote>}
            <p className="delivery-status">
              {row.delivery.status === "delivered"
                ? "Delivered to the demo hiring-team inbox"
                : row.delivery.status === "failed"
                  ? "Saved — delivery failed. Retry delivery on this request."
                  : row.delivery.status === "cancelled"
                    ? "Delivery cancelled"
                    : "Saved — delivery pending"}
            </p>
            {row.response_reason && (
              <p>Simulated hiring-team response: {row.response_reason}</p>
            )}
            {row.status === "accepted" && (
              <small>
                A separate follow-up meeting is recorded above. The previous
                interview is unchanged.
              </small>
            )}
            {row.status === "pending" && (
              <div className="follow-up-actions">
                {["queued", "failed"].includes(row.delivery.status) && (
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={busy}
                    onClick={() => delivery.mutate({ row })}
                  >
                    <RefreshCw size={13} />
                    Retry delivery
                  </Button>
                )}
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={busy}
                  onClick={() => cancel.mutate(row)}
                >
                  Cancel request
                </Button>
              </div>
            )}
          </article>
        ))}
      </div>
      {state.hasNextPage && (
        <Button
          size="sm"
          variant="outline"
          disabled={state.isFetchingNextPage}
          onClick={() => state.fetchNextPage()}
        >
          Load earlier requests
        </Button>
      )}
      {!!data.requests.length && (
        <details className="inline-demo-inbox">
          <summary>Demo hiring-team inbox</summary>
          <DemoHiringInbox applicationId={applicationId} />
        </details>
      )}
      {!!data.events.length && (
        <details>
          <summary>Interview & request event history</summary>
          <div className="follow-up-events">
            {data.events.map((event) => (
              <div key={event.id}>
                <strong>{label(event.event_type)}</strong>
                <small>
                  {interviewTime(event.created_at)} · {label(event.actor)} ·{" "}
                  {label(event.new_status)}
                </small>
              </div>
            ))}
          </div>
        </details>
      )}
    </section>
  );
}

function RecordInterview({
  applicationId,
  version,
  done,
}: {
  applicationId: string;
  version: number;
  done: () => void;
}) {
  const [start, setStart] = useState(() =>
    localDateInput(new Date(Date.now() - 86400000)),
  );
  const [status, setStatus] = useState("scheduled");
  const notice = useNotice();
  const record = useMutation({
    mutationFn: () =>
      api(`/applications/${applicationId}/meetings`, "POST", {
        starts_at: interviewUtc(start),
        duration_minutes: 30,
        status,
        expected_application_version: version,
        idempotency_key: crypto.randomUUID(),
      }),
    onSuccess: done,
    onError: (e: Error) => notice(e.message, true),
  });
  return (
    <form
      className="form-stack record-interview"
      onSubmit={(e) => {
        e.preventDefault();
        record.mutate();
      }}
    >
      <label>
        Interview start time
        <input
          type="datetime-local"
          value={start}
          onChange={(e) => setStart(e.target.value)}
          required
        />
      </label>
      <small>
        {interviewZone()} · 30-minute record · user-recorded information
      </small>
      <label>
        Interview outcome
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="scheduled">Scheduled / outcome unconfirmed</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
          <option value="no_show">No-show</option>
        </select>
      </label>
      <Button variant="outline" size="sm" disabled={record.isPending}>
        Save interview record
      </Button>
    </form>
  );
}

export function DemoHiringInbox({ applicationId }: { applicationId?: string }) {
  const query = useQuery({
    queryKey: ["follow-up-inbox"],
    queryFn: () =>
      api<{
        requests: (FollowUpRequest & { job_title: string; company: string })[];
      }>("/demo/follow-up-inbox"),
  });
  if (query.isPending) return <Loading />;
  if (query.error)
    return <ErrorState error={query.error} retry={() => query.refetch()} />;
  const rows = query.data!.requests.filter(
    (row) => !applicationId || row.application_id === applicationId,
  );
  return (
    <section
      className="demo-hiring-inbox"
      aria-label="Simulated hiring-team inbox"
    >
      <p className="follow-up-disclosure">
        Demo hiring team · only delivered synthetic requests appear here. These
        responses never contact or represent a real employer.
      </p>
      {rows.length ? (
        rows.map((row) => <DemoRequest key={row.id} row={row} />)
      ) : (
        <Empty
          title="No delivered requests"
          text="Save a follow-up request and deliver it to this in-app inbox. Failed deliveries remain on the candidate side for retry."
        />
      )}
    </section>
  );
}

function DemoRequest({
  row,
}: {
  row: FollowUpRequest & { job_title: string; company: string };
}) {
  const refresh = useRefreshFollowUps(),
    notice = useNotice();
  const [reason, setReason] = useState("");
  const respond = useMutation({
    mutationFn: (decision: "accepted" | "declined") =>
      api(`/demo/follow-up-requests/${row.id}/respond`, "POST", {
        decision,
        reason: reason.trim() || null,
        expected_version: row.version,
        idempotency_key: crypto.randomUUID(),
      }),
    onSuccess: (_, decision) => {
      refresh();
      notice(
        decision === "accepted"
          ? "Simulated acceptance saved. A separate meeting was created."
          : "Simulated decline recorded. Career memory is unchanged.",
      );
    },
    onError: (e: Error) => {
      refresh();
      notice(e.message, true);
    },
  });
  return (
    <article className="demo-request-card">
      <div className="row-between">
        <strong>{row.job_title}</strong>
        <Tag>{row.status}</Tag>
      </div>
      <small>{row.company} · Synthetic opportunity</small>
      <p>
        {interviewTime(row.proposed_start_at)} · {row.duration_minutes} minutes
      </p>
      <blockquote>
        {row.message || "No additional message provided."}
      </blockquote>
      {row.status === "pending" && (
        <>
          <label>
            Response reason (optional)
            <input
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              maxLength={1000}
            />
          </label>
          <div className="follow-up-actions">
            <Button
              size="sm"
              disabled={respond.isPending}
              onClick={() => respond.mutate("accepted")}
            >
              <Check size={14} />
              Accept proposed time
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={respond.isPending}
              onClick={() => respond.mutate("declined")}
            >
              Decline request
            </Button>
          </div>
        </>
      )}
      {row.status !== "pending" && row.response_reason && (
        <p>{row.response_reason}</p>
      )}
    </article>
  );
}
