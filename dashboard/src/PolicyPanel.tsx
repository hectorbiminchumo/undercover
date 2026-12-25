import type { ReactNode } from "react";
import { day, money } from "./format";
import type { ClaimHistory, Policy } from "./types";

function Facts({ facts }: Readonly<{ facts: [string, ReactNode][] }>) {
  return (
    <dl>
      {facts.map(([term, value]) => (
        <div key={term}>
          <dt>{term}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

const amount = (value: number) => <span className="mono">{money(value)}</span>;
const hours = (value: number) => <span className="mono">{value} hours</span>;

export function PolicyPanel({ policy }: Readonly<{ policy: Policy }>) {
  const { plan, trip } = policy;
  const electronics = policy.add_ons.find(
    (addOn) => addOn.electronics_per_item_limit,
  )?.electronics_per_item_limit;
  return (
    <section className="panel">
      <h2>Policy</h2>
      <Facts
        facts={[
          ["Policy", <span className="mono">{policy.policy_id}</span>],
          ["Plan", plan.name],
          [
            "Add-ons",
            policy.add_ons.map((addOn) => addOn.name).join(", ") || "None",
          ],
          ["Purchased", day(policy.purchased_on)],
          ["Destination", trip.destination],
          ["Departs", day(trip.departs_on)],
          ["Returns", day(trip.returns_on)],
          ["Trip cost", amount(trip.trip_cost)],
          ["Travelers", policy.travelers.join(", ")],
        ]}
      />
      <h3>Plan limits</h3>
      <Facts
        facts={[
          ["Trip cancellation", amount(plan.trip_cancellation_max)],
          ["Trip delay", amount(plan.trip_delay_max)],
          ["Trip delay wait", hours(plan.trip_delay_waiting_hours)],
          ["Baggage delay", amount(plan.baggage_delay_max)],
          ["Baggage delay wait", hours(plan.baggage_delay_waiting_hours)],
          ["Baggage", amount(plan.baggage_max)],
          ["Per item", amount(plan.per_item_limit)],
          ...(electronics
            ? [
                ["Per electronic item", amount(electronics)] as [
                  string,
                  ReactNode,
                ],
              ]
            : []),
          ["Passport", amount(plan.passport_max)],
          ["Emergency medical", amount(plan.emergency_medical_max)],
          ["Deductible", amount(plan.deductible)],
        ]}
      />
    </section>
  );
}

export function HistoryPanel({ history }: Readonly<{ history: ClaimHistory }>) {
  return (
    <section className="panel">
      <h2>Claim history</h2>
      <p className="muted">Customer since {day(history.customer_since)}</p>
      {history.previous_claims.length === 0 && <p>No earlier claims</p>}
      {history.previous_claims.map((claim) => (
        <article key={claim.claim_id} className="document">
          <h3>{claim.summary}</h3>
          <p className="muted">
            <span className="mono">{claim.claim_id}</span>, filed{" "}
            {day(claim.filed_on)}
          </p>
          {claim.outcome === "approved" ? (
            <p>Approved, {amount(claim.amount_paid)} paid</p>
          ) : (
            <p>Declined</p>
          )}
        </article>
      ))}
    </section>
  );
}
