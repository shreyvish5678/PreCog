import { Panel } from "@/components/ui/Panel";
import { prettyJson } from "@/lib/format";

type RawArtifactsPanelProps = {
  payload: unknown;
};

export function RawArtifactsPanel({ payload }: RawArtifactsPanelProps) {
  return (
    <Panel className="rounded-[28px]">
      <div className="mb-5">
        <div className="text-[11px] uppercase tracking-[0.22em] text-white/42">Raw artifacts</div>
        <h3 className="mt-2 text-2xl font-semibold text-white">Exact response cache</h3>
      </div>
      <pre className="max-h-[680px] overflow-auto rounded-[22px] bg-black/35 p-5 text-xs leading-6 text-white/72">{prettyJson(payload)}</pre>
    </Panel>
  );
}
