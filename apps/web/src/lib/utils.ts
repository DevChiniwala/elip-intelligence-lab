import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
export function label(value: string) {
  return value.replaceAll("_", " ").replace(/\b\w/g, (s) => s.toUpperCase());
}
export function percent(value: number | null | undefined) {
  return value == null ? "—" : `${Math.round(value * 100)}%`;
}
export function date(value: string | null | undefined) {
  return value
    ? new Date(
        value.endsWith("Z") ? value : value + (value.includes("T") ? "Z" : ""),
      ).toLocaleDateString("en", { month: "short", day: "numeric" })
    : "—";
}
