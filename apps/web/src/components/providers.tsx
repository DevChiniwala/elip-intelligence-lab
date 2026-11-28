"use client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createContext, useContext, useState } from "react";
import { CheckCircle2, X, AlertCircle } from "lucide-react";
const Notice = createContext<(text: string, error?: boolean) => void>(() => {});
export function useNotice() {
  return useContext(Notice);
}
export function Providers({ children }: { children: React.ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { retry: 1, staleTime: 15000, refetchOnWindowFocus: false },
          mutations: { retry: false },
        },
      }),
  );
  const [notice, setNotice] = useState<{ text: string; error: boolean } | null>(
    null,
  );
  return (
    <QueryClientProvider client={client}>
      <Notice.Provider
        value={(text, error = false) => setNotice({ text, error })}
      >
        {children}
        {notice && (
          <div
            className={`toast ${notice.error ? "toast-error" : ""}`}
            role={notice.error ? "alert" : "status"}
          >
            {notice.error ? (
              <AlertCircle size={18} />
            ) : (
              <CheckCircle2 size={18} />
            )}
            <span>{notice.text}</span>
            <button
              onClick={() => setNotice(null)}
              aria-label="Dismiss notification"
            >
              <X size={16} />
            </button>
          </div>
        )}
      </Notice.Provider>
    </QueryClientProvider>
  );
}
