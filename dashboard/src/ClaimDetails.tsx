import { label, money } from "./format";
import type { Claim } from "./types";

export function ClaimDetails({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <>
      <section className="panel">
        <h2>What happened</h2>
        <p className="story">{claim.story}</p>
      </section>

      <section className="panel">
        <h2>What they&apos;re claiming</h2>
        <table className="items">
          <thead>
            <tr>
              <th>Item</th>
              <th>Category</th>
              <th className="number">Amount</th>
            </tr>
          </thead>
          <tbody>
            {claim.items.map((item) => (
              <tr key={item.description}>
                <td>{item.description}</td>
                <td className="muted">{label(item.category)}</td>
                <td className="mono number">{money(item.amount)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th colSpan={2}>Total claimed</th>
              <td className="mono number">{money(claim.amount_claimed)}</td>
            </tr>
          </tfoot>
        </table>
      </section>

      <section className="panel">
        <h2>Documents</h2>
        {claim.documents.map((document) => (
          <article key={document.name} className="document">
            <h3>{document.name}</h3>
            <p className="muted">{label(document.type)}</p>
            <p>{document.content}</p>
          </article>
        ))}
      </section>
    </>
  );
}
