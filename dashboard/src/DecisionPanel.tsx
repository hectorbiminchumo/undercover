import { OutcomeBadge } from "./Badges";
import { moment, money } from "./format";
import { SignOff } from "./SignOff";
import type { Claim } from "./types";

function PaymentLine({ claim }: Readonly<{ claim: Claim }>) {
  const { payment, status } = claim;
  if (payment) {
    return (
      <p>
        Paid on {moment(payment.paid_at)}
        {payment.signed_off_by && `, signed off by ${payment.signed_off_by}`}
      </p>
    );
  }
  if (status === "awaiting_sign_off") {
    return <p>Not paid. This payout needs a handler&apos;s sign-off.</p>;
  }
  return <p>Not paid yet</p>;
}

export function DecisionPanel({
  claim,
  onSignOff,
}: Readonly<{ claim: Claim; onSignOff: () => Promise<void> }>) {
  const { decision } = claim;
  if (!decision) {
    return (
      <section className="panel verdict">
        <h2>Decision</h2>
        <p className="muted">
          {claim.status === "in_progress"
            ? "The agent is working on this claim."
            : "No decision yet. This claim is waiting for the agent."}
        </p>
      </section>
    );
  }
  const approved = decision.decision === "approve";
  return (
    <section className="panel verdict">
      <h2>Decision</h2>
      <div className="outcome-line">
        <OutcomeBadge outcome={decision.decision} />
        {approved && (
          <strong className="mono payout">{money(decision.payout)}</strong>
        )}
      </div>
      <blockquote>{decision.reason}</blockquote>
      <p>
        <span className="muted">Policy section</span> {decision.section}
      </p>
      {approved && <PaymentLine claim={claim} />}
      {claim.status === "awaiting_sign_off" && (
        <SignOff
          claimId={claim.claim_id}
          payout={decision.payout}
          onSignOff={onSignOff}
        />
      )}
    </section>
  );
}
