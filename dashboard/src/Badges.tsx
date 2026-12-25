import { OUTCOMES, STATUSES } from "./format";
import type { Outcome, Status } from "./types";

export function StatusBadge({ status }: Readonly<{ status: Status }>) {
  return (
    <span className="status">
      <span className={`dot ${status}`} />
      {STATUSES[status]}
    </span>
  );
}

export function OutcomeBadge({ outcome }: Readonly<{ outcome: Outcome }>) {
  return <span className={`outcome ${outcome}`}>{OUTCOMES[outcome]}</span>;
}
