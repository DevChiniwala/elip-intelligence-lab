export function localDateInput(date: Date) {
  const part = (value: number) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${part(date.getMonth() + 1)}-${part(date.getDate())}T${part(date.getHours())}:${part(date.getMinutes())}`;
}

export function interviewUtc(local: string) {
  const date = new Date(local);
  if (!local || Number.isNaN(date.getTime()) || localDateInput(date) !== local)
    throw new Error(
      "Choose a valid local time. This time may not exist during a daylight-saving change.",
    );
  return date.toISOString();
}

export function interviewTime(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function interviewZone() {
  return Intl.DateTimeFormat().resolvedOptions().timeZone;
}
