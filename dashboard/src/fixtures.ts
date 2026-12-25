import { vi } from "vitest";
import type { Claim, ClaimHistory, Policy } from "./types";

export const claim: Claim = {
  claim_id: "CLM-1001",
  customer_name: "Maya Patel",
  claim_type: "trip_delay",
  summary: "Flight home canceled by the airline",
  submitted_on: "2026-06-24",
  amount_claimed: 1420,
  status: "waiting",
  decision: null,
  incident_date: "2026-06-18",
  incident_location: "Rome, Italy",
  story: "My flight home from Rome was canceled.",
  items: [
    { description: "Airport hotel", category: "accommodation", amount: 1245 },
    { description: "Dinner and breakfast", category: "meals", amount: 175 },
  ],
  documents: [
    {
      name: "Cancellation notice",
      type: "carrier_report",
      content: "Flight MA 611 was canceled because of crew availability.",
    },
  ],
  payment: null,
};

export const approval: Claim["decision"] = {
  decision: "approve",
  payout: 1250,
  section: "3. Trip Delay",
  reason: "The delay was longer than the waiting period.",
  decided_at: "2026-06-25T12:00:00Z",
};

export const policy: Policy = {
  policy_id: "POL-2001",
  plan: {
    name: "UnderCover Premium",
    trip_cancellation_max: 5000,
    trip_delay_waiting_hours: 6,
    trip_delay_max: 800,
    baggage_delay_waiting_hours: 12,
    baggage_delay_max: 300,
    baggage_max: 1500,
    per_item_limit: 300,
    passport_max: 250,
    emergency_medical_max: 100000,
    deductible: 50,
  },
  add_ons: [{ name: "Electronics Plus", electronics_per_item_limit: 1200 }],
  purchased_on: "2026-04-22",
  trip: {
    destination: "Rome, Italy",
    departs_on: "2026-06-10",
    returns_on: "2026-06-18",
    trip_cost: 3100,
  },
  travelers: ["Maya Patel"],
};

export const history: ClaimHistory = {
  customer_name: "Maya Patel",
  customer_since: "2023-04-11",
  previous_claims: [
    {
      claim_id: "CLM-0412",
      filed_on: "2024-08-19",
      summary: "Checked bag arrived 30 hours late in Lisbon",
      outcome: "approved",
      amount_paid: 140,
    },
  ],
};

/** Answer each path with JSON, and any other path with a 404. */
export function stubBackend(replies: Record<string, unknown>) {
  const backend = vi.fn((url: string) =>
    Promise.resolve(
      url in replies
        ? Response.json(replies[url])
        : Response.json(
            { detail: "There is no claim CLM-9999." },
            { status: 404 },
          ),
    ),
  );
  vi.stubGlobal("fetch", backend);
  return backend;
}
