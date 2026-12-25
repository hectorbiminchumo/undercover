import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { App } from "./App";
import {
  approval,
  claim,
  conflict,
  handlers,
  history,
  policy,
  stubBackend,
} from "./fixtures";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

function open(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

const CLAIM = "/api/claims/CLM-1001";
const page = { [`${CLAIM}/policy`]: policy, [`${CLAIM}/history`]: history };

it("lists the queue and opens a claim", async () => {
  stubBackend({
    "/api/claims": [
      claim,
      {
        ...claim,
        claim_id: "CLM-1002",
        status: "awaiting_sign_off",
        decision: approval,
      },
    ],
    [CLAIM]: claim,
    ...page,
  });
  open("/");
  const [, first, second] = await screen.findAllByRole("row");
  expect(within(first).getByText("Maya Patel")).toBeDefined();
  expect(within(first).getByText("Trip delay")).toBeDefined();
  expect(within(first).getByText("$1,420.00")).toBeDefined();
  expect(within(first).getByText("Waiting")).toBeDefined();
  expect(within(second).getByText("Waiting for sign-off")).toBeDefined();
  expect(within(second).getByText("Approved")).toBeDefined();
  expect(within(second).getByText("$1,250.00")).toBeDefined();
  const counts = within(screen.getByLabelText("Claims in each state"));
  expect(counts.getAllByText("1")).toHaveLength(2);

  fireEvent.click(screen.getByRole("link", { name: "CLM-1001" }));
  expect(
    await screen.findByRole("heading", { level: 1, name: claim.summary }),
  ).toBeDefined();
});

it("shows a claim in full", async () => {
  stubBackend({ [CLAIM]: claim, ...page });
  open("/claims/CLM-1001");
  expect(await screen.findByText(claim.story)).toBeDefined();
  expect(screen.getByText("Airport hotel")).toBeDefined();
  expect(screen.getByText("$1,245.00")).toBeDefined();
  expect(screen.getByText("Cancellation notice")).toBeDefined();
  expect(screen.getByText(/waiting for the agent/)).toBeDefined();
  expect(await screen.findByText("UnderCover Premium")).toBeDefined();
  expect(screen.getByText("Per electronic item")).toBeDefined();
  expect(await screen.findByText("$140.00")).toBeDefined();
});

it("shows the decision, its reasons and the payment", async () => {
  stubBackend({
    [CLAIM]: {
      ...claim,
      status: "decided",
      decision: approval,
      payment: {
        amount: 1250,
        paid_at: "2026-06-25T13:00:00Z",
        signed_off_by: "Dana Whitfield",
      },
    },
    ...page,
  });
  open("/claims/CLM-1001");
  expect(await screen.findByText("$1,250.00")).toBeDefined();
  expect(
    screen.getByText("The delay was longer than the waiting period."),
  ).toBeDefined();
  expect(screen.getByText("3. Trip Delay")).toBeDefined();
  expect(screen.getByText(/signed off by Dana Whitfield/)).toBeDefined();
});

it("shows no payout on a declined claim", async () => {
  stubBackend({
    [CLAIM]: {
      ...claim,
      status: "decided",
      decision: { ...approval, decision: "decline", payout: 0 },
    },
    [`${CLAIM}/history`]: { ...history, previous_claims: [] },
  });
  open("/claims/CLM-1001");
  expect(await screen.findByText("Declined")).toBeDefined();
  expect(screen.queryByText("$0.00")).toBeNull();
  expect(screen.queryByText(/paid/i)).toBeNull();
  expect(await screen.findByText("No earlier claims")).toBeDefined();
});

it("says when a claim doesn't exist", async () => {
  stubBackend({});
  open("/claims/CLM-9999");
  expect((await screen.findByRole("alert")).textContent).toBe(
    "There is no claim CLM-9999.",
  );
});

it.each([
  ["refuses the connection", () => Promise.reject(new Error("offline"))],
  [
    "is down behind the proxy",
    () => Promise.resolve(new Response(null, { status: 500 })),
  ],
])("says when the backend %s", async (_, reply) => {
  vi.stubGlobal("fetch", vi.fn(reply));
  open("/");
  expect((await screen.findByRole("alert")).textContent).toContain(
    "backend isn't responding",
  );
});

it("shows the agent's steps as they happen", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  const read = {
    title: "Read the claim",
    detail: "",
    created_at: "2026-06-25T12:00:00Z",
  };
  const replies: Record<string, unknown> = {
    [CLAIM]: { ...claim, status: "in_progress" },
    [`${CLAIM}/steps`]: [read],
    ...page,
  };
  stubBackend(replies);
  open("/claims/CLM-1001");
  expect(await screen.findByText("Read the claim")).toBeDefined();
  expect(screen.getByText("Working")).toBeDefined();
  expect(screen.queryByText("Declined")).toBeNull();

  replies[`${CLAIM}/steps`] = [
    read,
    {
      title: "Declined",
      detail: "3. Trip Delay",
      created_at: "2026-06-25T12:00:04Z",
    },
  ];
  replies[CLAIM] = {
    ...claim,
    status: "decided",
    decision: { ...approval, decision: "decline", payout: 0 },
  };
  await act(() => vi.advanceTimersByTimeAsync(2000));
  const steps = within(screen.getByLabelText("Agent's steps"));
  expect(steps.getAllByRole("listitem")).toHaveLength(2);
  expect(steps.getByText("Declined")).toBeDefined();
  expect(screen.queryByText("Working")).toBeNull();
});

const held = { ...claim, status: "awaiting_sign_off", decision: approval };

async function signOff() {
  const names = await screen.findByLabelText("Signing off as");
  await screen.findByRole("option", { name: "Dana Whitfield" });
  expect(screen.queryByRole("option", { name: "New Starter" })).toBeNull();
  fireEvent.change(names, { target: { value: "HND-01" } });
  fireEvent.click(
    screen.getByRole("button", { name: "Sign off and pay $1,250.00" }),
  );
}

it("signs off a payout over the limit", async () => {
  const replies: Record<string, unknown> = {
    [CLAIM]: held,
    "/api/handlers": handlers,
    ...page,
  };
  replies[`${CLAIM}/sign-off`] = (body: string) => {
    expect(JSON.parse(body)).toEqual({ handler_id: "HND-01" });
    replies[CLAIM] = {
      ...held,
      status: "decided",
      payment: {
        amount: 1250,
        paid_at: "2026-06-25T13:00:00Z",
        signed_off_by: "Dana Whitfield",
      },
    };
    return Response.json(replies[CLAIM]);
  };
  stubBackend(replies);
  open("/claims/CLM-1001");
  await signOff();
  expect(await screen.findByText(/signed off by Dana Whitfield/)).toBeDefined();
  expect(screen.queryByRole("button")).toBeNull();
});

it("says why a sign-off was refused", async () => {
  stubBackend({
    [CLAIM]: held,
    "/api/handlers": handlers,
    [`${CLAIM}/sign-off`]: conflict("CLM-1001 isn't waiting for sign-off."),
    ...page,
  });
  open("/claims/CLM-1001");
  await signOff();
  expect((await screen.findByRole("alert")).textContent).toBe(
    "CLM-1001 isn't waiting for sign-off.",
  );
});

it("shows the agent's instructions, read only", async () => {
  stubBackend({
    "/api/instructions": {
      text: "# The agent\n\nDecide the claim.\n\n| Benefit | Economy |\n|---|---|\n| Trip Delay | $300 |",
    },
  });
  open("/instructions");
  expect(
    await screen.findByRole("heading", { name: "The agent" }),
  ).toBeDefined();
  expect(screen.getByRole("cell", { name: "$300" })).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.queryByRole("button")).toBeNull();
});
