import { Link } from "react-router";
import { useApi } from "./api";
import { OutcomeBadge, StatusBadge } from "./Badges";
import { label, money, STATUSES } from "./format";
import type { ClaimSummary, Status } from "./types";

function Counts({ claims }: Readonly<{ claims: ClaimSummary[] }>) {
  return (
    <ul className="counts" aria-label="Claims in each state">
      {(Object.keys(STATUSES) as Status[]).map((status) => (
        <li key={status} className="panel">
          <span className="mono">
            {claims.filter((claim) => claim.status === status).length}
          </span>
          <StatusBadge status={status} />
        </li>
      ))}
    </ul>
  );
}

function Row({ claim }: Readonly<{ claim: ClaimSummary }>) {
  const { decision } = claim;
  return (
    <tr>
      <td className="id">
        <Link to={`/claims/${claim.claim_id}`} className="mono">
          {claim.claim_id}
        </Link>
      </td>
      <td className="customer">{claim.customer_name}</td>
      <td className="type">{label(claim.claim_type)}</td>
      <td className="summary">{claim.summary}</td>
      <td className="claimed mono number">{money(claim.amount_claimed)}</td>
      <td className="state">
        <StatusBadge status={claim.status} />
      </td>
      <td className="decision">
        {decision && <OutcomeBadge outcome={decision.decision} />}
      </td>
      <td className="payout mono number">
        {decision?.decision === "approve" && money(decision.payout)}
      </td>
    </tr>
  );
}

export function Queue() {
  const { data: claims, error } = useApi<ClaimSummary[]>("/claims");
  return (
    <>
      <h1>Claims queue</h1>
      {error && <p role="alert">{error}</p>}
      {claims && (
        <>
          <Counts claims={claims} />
          <div className="panel queue">
            <table>
              <thead>
                <tr>
                  <th>Claim</th>
                  <th>Customer</th>
                  <th>Type</th>
                  <th>Summary</th>
                  <th className="number">Claimed</th>
                  <th>State</th>
                  <th>Decision</th>
                  <th className="number">Payout</th>
                </tr>
              </thead>
              <tbody>
                {claims.map((claim) => (
                  <Row key={claim.claim_id} claim={claim} />
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
