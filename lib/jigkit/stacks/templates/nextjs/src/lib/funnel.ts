// Funnel events: one per journey step (journeys/*.md), named "<journey>.<step>".
// Kept in sessionStorage so a browser test can read the whole path; send them to your
// analytics tool here when you have one.
const KEY = "funnel";

export function track(event: string): void {
  if (typeof window === "undefined") return;
  const seen: string[] = JSON.parse(window.sessionStorage.getItem(KEY) ?? "[]");
  if (seen[seen.length - 1] === event) return; // a re-render is not a second visit
  window.sessionStorage.setItem(KEY, JSON.stringify([...seen, event]));
}

export function recorded(): string[] {
  return JSON.parse(window.sessionStorage.getItem(KEY) ?? "[]");
}
