import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-6 text-foreground">
      <div className="deck-panel max-w-xl rounded-[32px] p-10 text-center">
        <div className="text-[11px] uppercase tracking-[0.24em] text-white/44">404</div>
        <h1 className="mt-4 text-4xl font-semibold text-white">That route does not exist in this simulation.</h1>
        <p className="mt-4 text-sm leading-7 text-white/62">
          Head back to the landing page or open the live orchestrator demo.
        </p>
        <div className="mt-6 flex items-center justify-center gap-3">
          <Link to="/" className="rounded-full border border-white/12 px-5 py-3 text-sm font-semibold text-white/76 hover:bg-white/6 hover:text-white">
            Home
          </Link>
          <Link to="/demo" className="rounded-full bg-gradient-to-r from-[#ff7a45] to-[#ffd66b] px-5 py-3 text-sm font-semibold text-slate-950">
            Demo
          </Link>
        </div>
      </div>
    </div>
  );
}
