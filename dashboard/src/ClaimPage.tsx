import { Link } from "react-router";
import { useApi } from "./api";
import { StatusBadge } from "./Badges";
import { ClaimDetails } from "./ClaimDetails";
import { DecisionPanel } from "./DecisionPanel";
import { day, label } from "./format";
import { HistoryPanel, PolicyPanel } from "./PolicyPanel";
import type { Claim, ClaimHistory, Policy } from "./types";

export function ClaimPage({ claimId }: Readonly<{ claimId: string }>) {
  const path = `/claims/${claimId}`;
  const { data: claim, error } = useApi<Claim>(path);
  const { data: policy } = useApi<Policy>(`${path}/policy`);
  const { data: history } = useApi<ClaimHistory>(`${path}/history`);
  return (
    <>
      <Link to="/" className="back">
        Back to the queue
      </Link>
      {error && <p role="alert">{error}</p>}
      {claim && (
        <>
          <div className="claim-heading">
            <p>
              <span className="mono">{claim.claim_id}</span>
              <StatusBadge status={claim.status} />
            </p>
            <h1>{claim.summary}</h1>
            <p className="muted">
              {claim.customer_name}. {label(claim.claim_type)} in{" "}
              {claim.incident_location} on {day(claim.incident_date)}, submitted{" "}
              {day(claim.submitted_on)}.
            </p>
          </div>
          <div className="columns">
            <div>
              <DecisionPanel claim={claim} />
              <ClaimDetails claim={claim} />
            </div>
            <div>
              {policy && <PolicyPanel policy={policy} />}
              {history && <HistoryPanel history={history} />}
            </div>
          </div>
        </>
      )}
    </>
  );
}
