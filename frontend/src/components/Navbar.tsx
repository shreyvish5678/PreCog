import { motion } from "framer-motion";
import { useLocation, useNavigate } from "react-router-dom";

export function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();
  const isDemo = location.pathname === "/demo";

  return (
    <motion.nav
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
      className="fixed left-0 right-0 top-0 z-50 border-b border-border/50 bg-background/80 backdrop-blur-md"
    >
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-6">
        <button onClick={() => navigate("/")} className="flex items-center gap-2 transition-opacity hover:opacity-80">
          <div className="h-2 w-2 rounded-full bg-primary animate-pulse-dim" />
          <span className="font-mono text-sm font-semibold uppercase tracking-widest text-text-bright">PreCog</span>
        </button>

        <div className="flex items-center gap-6">
          {!isDemo && (
            <div className="hidden items-center gap-8 md:flex">
              <a href="#system" className="font-mono text-xs uppercase tracking-wider text-muted-foreground transition-colors duration-200 hover:text-primary">
                System
              </a>
              <a href="#pipeline" className="font-mono text-xs uppercase tracking-wider text-muted-foreground transition-colors duration-200 hover:text-primary">
                Pipeline
              </a>
              <a href="#simulation" className="font-mono text-xs uppercase tracking-wider text-muted-foreground transition-colors duration-200 hover:text-primary">
                Simulation
              </a>
            </div>
          )}

          <button
            onClick={() => navigate(isDemo ? "/" : "/demo")}
            className="rounded font-mono text-xs bg-primary px-4 py-1.5 text-primary-foreground transition-opacity duration-200 hover:opacity-90"
          >
            {isDemo ? "Back to Home" : "Try Demo"}
          </button>
        </div>
      </div>
    </motion.nav>
  );
}

export default Navbar;
