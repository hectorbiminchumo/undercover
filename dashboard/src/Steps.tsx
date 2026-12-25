import { time } from "./format";
import type { Step } from "./types";

export function Steps({
  steps,
  working,
}: Readonly<{ steps: Step[]; working: boolean }>) {
  return (
    <section className="panel steps">
      <h2>What the agent did</h2>
      {steps.length === 0 && !working && (
        <p className="muted">The agent hasn&apos;t worked on this claim yet.</p>
      )}
      <ol aria-live="polite" aria-label="Agent's steps">
        {steps.map((step) => (
          <li key={step.created_at}>
            <time dateTime={step.created_at} className="mono muted">
              {time(step.created_at)}
            </time>
            <div>
              <h3>{step.title}</h3>
              {step.detail && <p>{step.detail}</p>}
            </div>
          </li>
        ))}
      </ol>
      {working && (
        <p className="status">
          <span className="dot in_progress" />
          Working
        </p>
      )}
    </section>
  );
}
