"use client";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
import { RefreshCw } from "lucide-react";
import { api } from "@/lib/api";
import type {
  CareerItemInput,
  Change,
  Demo,
  MemoryPreviewHandler,
  Preference,
  Preview,
} from "@/lib/types";
import { Modal } from "@/components/ui/dialog";
import { useNotice } from "@/components/providers";
import { Overview } from "@/features/overview";
import { Memory } from "@/features/memory";
import { MatchPage } from "@/features/matches";
import { Tracker } from "@/features/tracker";
import { InsightsPage } from "@/features/insights";
import { EvaluationPage } from "@/features/evaluation";
import { SettingsPage } from "@/features/settings";
import { CareerChat } from "@/features/chat";
import { ResumeStudio } from "@/features/resume";
import { Loading, ErrorState } from "@/features/common";
import { PreviewPanel } from "@/features/preview";

export function Workbench({ section }: { section: string }) {
  const client = useQueryClient(),
    notice = useNotice();
  const demo = useQuery({
    queryKey: ["demo"],
    queryFn: () => api<Demo>("/demo"),
  });
  const preferences = useQuery({
    queryKey: ["preferences"],
    queryFn: () =>
      api<{ preferences: Preference[]; revision: number }>("/preferences"),
    refetchInterval: 30_000,
  });
  const [preview, setPreview] = useState<Preview | null>(null),
    [previewSuggestion, setPreviewSuggestion] = useState<string | undefined>();
  const invalidate = () => client.invalidateQueries();
  const previewMutation = useMutation({
    mutationFn: ({
      changes,
      suggestionId,
      items,
    }: {
      changes: Change[];
      suggestionId?: string;
      items?: CareerItemInput[];
    }) =>
      api<Preview>("/matches/preview", "POST", {
        changes,
        item_operations: items ?? [],
        expected_revision: preferences.data?.revision ?? 0,
        suggestion_id: suggestionId,
      }),
    onSuccess: (data, vars) => {
      setPreview(data);
      setPreviewSuggestion(vars.suggestionId);
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const load = useMutation({
    mutationFn: () => api("/demo/canonical", "POST"),
    onSuccess: () => {
      invalidate();
      notice(
        "Canonical synthetic scenario loaded. Start with a Bengaluru impact preview.",
      );
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const draftPreview = useMutation({
    mutationFn: ({
      conversationId,
      messageId,
    }: {
      conversationId: string;
      messageId: string;
    }) =>
      api<Preview>(
        `/conversations/${conversationId}/messages/${messageId}/preview`,
        "POST",
      ),
    onSuccess: (data) => {
      setPreviewSuggestion(undefined);
      setPreview(data);
      invalidate();
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const commit = useMutation({
    mutationFn: () =>
      previewSuggestion
        ? api(`/feedback/suggestions/${previewSuggestion}/confirm`, "POST", {
            preview_id: preview?.id,
          })
        : api(`/matches/preview/${preview?.id}/commit`, "POST"),
    onSuccess: () => {
      setPreview(null);
      invalidate();
      notice("Career memory updated. Recommendations have been recalculated.");
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const cancel = useMutation({
    mutationFn: () => api(`/matches/preview/${preview?.id}`, "DELETE"),
    onSuccess: () => {
      setPreview(null);
      invalidate();
      notice("Preview cancelled. Active memory is unchanged.");
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const openPreview: MemoryPreviewHandler = (changes, suggestionId, items) =>
    previewMutation.mutate({ changes, suggestionId, items });
  if (demo.isPending || preferences.isPending) return <Loading />;
  if (demo.error || preferences.error)
    return (
      <ErrorState
        error={(demo.error ?? preferences.error) as Error}
        retry={() => {
          demo.refetch();
          preferences.refetch();
        }}
      />
    );
  const prefs = preferences.data?.preferences ?? [],
    revision = preferences.data?.revision ?? 0;
  return (
    <>
      <AnimatePresence mode="wait">
        <motion.div
          key={section}
          initial={{ opacity: 0, y: 5 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.16 }}
          className="page-content"
        >
          {section === "overview" && (
            <Overview
              demo={demo.data!}
              prefs={prefs}
              load={() => load.mutate()}
              loading={load.isPending}
              onPreview={openPreview}
            />
          )}
          {section === "chat" && (
            <CareerChat
              prefs={prefs}
              revision={revision}
              mode={demo.data!.extraction_mode}
              onReviewDraft={(conversationId, messageId) =>
                draftPreview.mutate({ conversationId, messageId })
              }
              previewPending={draftPreview.isPending}
            />
          )}
          {section === "resume" && <ResumeStudio />}
          {section === "memory" && (
            <Memory
              prefs={prefs}
              revision={revision}
              onPreview={openPreview}
              pending={previewMutation.isPending}
            />
          )}
          {section === "matches" && (
            <MatchPage prefs={prefs} onPreview={openPreview} />
          )}
          {section === "applications" && <Tracker />}
          {section === "insights" && <InsightsPage onPreview={openPreview} />}
          {section === "evaluations" && <EvaluationPage />}
          {section === "settings" && (
            <SettingsPage
              demo={demo.data!}
              revision={revision}
              load={() => load.mutate()}
              loading={load.isPending}
            />
          )}
        </motion.div>
      </AnimatePresence>
      {(previewMutation.isPending || draftPreview.isPending) && (
        <div className="calculating" role="status">
          <RefreshCw size={16} className="spin" />
          Calculating both rankings from one corpus snapshot…
        </div>
      )}
      <Modal
        open={!!preview}
        onClose={() => {
          if (!commit.isPending && !cancel.isPending) cancel.mutate();
        }}
        title="See what changes. Then decide."
        description="A real ranking comparison. Your active career memory has not changed."
        wide
      >
        {preview && (
          <PreviewPanel
            preview={preview}
            commit={() => commit.mutate()}
            cancel={() => cancel.mutate()}
            pending={commit.isPending || cancel.isPending}
          />
        )}
      </Modal>
    </>
  );
}
