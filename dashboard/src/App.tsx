import { Link, NavLink, Route, Routes, useParams } from "react-router";
import { ClaimPage } from "./ClaimPage";
import { Instructions } from "./Instructions";
import { Queue } from "./Queue";

function ClaimRoute() {
  const { claimId = "" } = useParams();
  return <ClaimPage key={claimId} claimId={claimId} />;
}

export function App() {
  return (
    <>
      <header className="masthead">
        <Link to="/" className="wordmark">
          <img src="/favicon.svg" alt="" width="32" height="32" />
          UnderCover
        </Link>
        <nav>
          <NavLink to="/" end>
            Queue
          </NavLink>
          <NavLink to="/instructions">Instructions</NavLink>
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Queue />} />
          <Route path="/instructions" element={<Instructions />} />
          <Route path="/claims/:claimId" element={<ClaimRoute />} />
        </Routes>
      </main>
    </>
  );
}
