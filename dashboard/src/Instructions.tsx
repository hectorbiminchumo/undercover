import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useApi } from "./api";

export function Instructions() {
  const { data, error } = useApi<{ text: string }>("/instructions");
  return (
    <>
      <div className="claim-heading">
        <h1>Agent instructions</h1>
        <p className="muted">
          What the agent is given with every claim, word for word. This page is
          read only.
        </p>
      </div>
      {error && <p role="alert">{error}</p>}
      {data && (
        <article className="panel prose">
          <Markdown
            remarkPlugins={[remarkGfm]}
            components={{ h1: "h2", h2: "h3" }}
          >
            {data.text}
          </Markdown>
        </article>
      )}
    </>
  );
}
