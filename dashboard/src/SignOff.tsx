import { type SubmitEvent, useState } from "react";
import { request, useApi } from "./api";
import { money } from "./format";
import type { Handler } from "./types";

export function SignOff({
  claimId,
  payout,
  onSignOff,
}: Readonly<{
  claimId: string;
  payout: number;
  onSignOff: () => Promise<void>;
}>) {
  const { data: handlers } = useApi<Handler[]>("/handlers");
  const [handlerId, setHandlerId] = useState("");
  const [sending, setSending] = useState(false);
  const [problem, setProblem] = useState<string>();

  async function signOff(event: SubmitEvent) {
    event.preventDefault();
    setSending(true);
    try {
      await request(`/claims/${claimId}/sign-off`, { handler_id: handlerId });
      await onSignOff();
    } catch (error) {
      setProblem((error as Error).message);
    }
    setSending(false);
  }

  return (
    <form className="sign-off" onSubmit={(event) => void signOff(event)}>
      <label htmlFor="handler">Signing off as</label>
      <div>
        <select
          id="handler"
          required
          value={handlerId}
          onChange={(event) => {
            setHandlerId(event.target.value);
          }}
        >
          <option value="">Choose your name</option>
          {handlers
            ?.filter((handler) => handler.can_approve_over_limit)
            .map((handler) => (
              <option key={handler.handler_id} value={handler.handler_id}>
                {handler.name}
              </option>
            ))}
        </select>
        <button type="submit" disabled={sending}>
          Sign off and pay {money(payout)}
        </button>
      </div>
      {problem && <p role="alert">{problem}</p>}
      <p className="muted">
        If you don&apos;t agree with the decision, don&apos;t sign it off. The
        claim stays unpaid.
      </p>
    </form>
  );
}
