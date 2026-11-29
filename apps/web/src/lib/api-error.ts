export type ApiFailure = {
  error?: {
    code?: string;
    message?: string;
    retryable?: boolean;
    details?: Record<string, unknown>;
  };
  request_id?: string;
};

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public code: string,
    public retryable: boolean,
    public details: Record<string, unknown>,
    public requestId?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function responseError(
  status: number,
  data: ApiFailure | null,
  fallback: string,
  requestId?: string,
): ApiError {
  return new ApiError(
    data?.error?.message ?? fallback,
    status,
    data?.error?.code ?? "service_error",
    data?.error?.retryable ?? status >= 500,
    data?.error?.details ?? {},
    data?.request_id ?? requestId,
  );
}

export function clearFollowUpDrafts() {
  if (typeof window === "undefined") return;
  for (const key of Object.keys(sessionStorage))
    if (key.startsWith("elip-follow-up")) sessionStorage.removeItem(key);
}
