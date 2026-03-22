import type { BackendStatus } from "@/types/orchestrator";

import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";

type StatusRailProps = {
  isRunning: boolean;
  timeline: Array<{ title: string; detail: string; tone: "good" | "warn" | "bad" }>;
  backends: BackendStatus[] | null;
  error: string | null;
};

export function StatusRail({ isRunning, timeline, backends, error }: StatusRailProps) {
  return (
    <div className="grid gap-4">
      <Panel className="space-y-4 rounded-[26px]">
        <div className="flex items-center justify-between gap-3">
          <div>
            <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Workflow status</div>
            <div className="mt-2 text-xl font-semibold text-white">{isRunning ? "Running" : "Ready"}</div>
          </div>
          <Badge tone={error ? "bad" : isRunning ? "warn" : "good"}>{error ? "error" : isRunning ? "active" : "stable"}</Badge>
        </div>

        <div className="space-y-3">
          {timeline.length ? (
            timeline.map((item) => (
              <div key={`${item.title}-${item.detail}`} className="rounded-[20px] border border-white/8 bg-white/5 p-4">
                <div className="flex items-center justify-between gap-3">
                  <div className="text-sm font-semibold text-white">{item.title}</div>
                  <Badge tone={item.tone === "bad" ? "bad" : item.tone === "warn" ? "warn" : "good"}>{item.tone}</Badge>
                </div>
                <div className="mt-2 text-sm leading-6 text-white/58">{item.detail}</div>
              </div>
            ))
          ) : (
            <div className="rounded-[20px] border border-dashed border-white/12 px-4 py-5 text-sm leading-6 text-white/48">
              Run the workflow to capture backend checks, dossier compilation, ranking, and branch selection.
            </div>
          )}
        </div>
      </Panel>

      <Panel className="space-y-4 rounded-[26px]">
        <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Backend stack</div>
        <div className="space-y-3">
          {backends?.length ? (
            backends.map((backend) => (
              <div key={backend.backend} className="rounded-[18px] border border-white/8 bg-white/5 p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={backend.available ? "good" : "warn"}>{backend.backend}</Badge>
                  <Badge>{backend.available ? "available" : "missing"}</Badge>
                  {backend.used_in_run && <Badge tone="good">used</Badge>}
                  {!backend.used_in_run && backend.attempted_in_run && <Badge tone="warn">attempted</Badge>}
                </div>
                <div className="mt-2 text-sm leading-6 text-white/56">{backend.notes.join(" ")}</div>
              </div>
            ))
          ) : (
            <div className="rounded-[18px] border border-dashed border-white/12 px-4 py-5 text-sm text-white/48">
              No backend status yet.
            </div>
          )}
        </div>
      </Panel>

      {error && (
        <Panel className="rounded-[26px] border border-rose-300/15 bg-rose-400/10">
          <div className="space-y-2">
            <div className="text-[11px] uppercase tracking-[0.22em] text-rose-100/70">Error</div>
            <div className="text-sm leading-7 text-rose-50">{error}</div>
          </div>
        </Panel>
      )}
    </div>
  );
}
