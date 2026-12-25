import type { Outcome, Status } from "./types";

export const STATUSES: Record<Status, string> = {
  waiting: "Waiting",
  in_progress: "In progress",
  awaiting_sign_off: "Waiting for sign-off",
  decided: "Decided",
};

export const OUTCOMES: Record<Outcome, string> = {
  approve: "Approved",
  decline: "Declined",
  refer: "Referred",
};

const dollars = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});
const days = new Intl.DateTimeFormat("en-US", {
  dateStyle: "medium",
  timeZone: "UTC",
});
const moments = new Intl.DateTimeFormat("en-US", {
  dateStyle: "medium",
  timeStyle: "short",
});

const times = new Intl.DateTimeFormat("en-US", { timeStyle: "medium" });

export const money = (amount: number) => dollars.format(amount);
export const day = (date: string) => days.format(new Date(date));
export const moment = (at: string) => moments.format(new Date(at));

export const time = (at: string) => times.format(new Date(at));

/** Turn a code such as trip_delay into a label such as Trip delay. */
export function label(code: string) {
  const words = code.replaceAll("_", " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}
