export type WorkflowPreset = {
  label: string;
  value: string;
  maxBranches: number;
  maxSteps: number;
  note: string;
};

export const teamRankingPrompt =
  "based on this who would u suggest this task too rank, how would you do collorbation if needed. (you dont need to use all 4 but if it works uc an use all 4)";

export const websocketSprintPrompt =
  "We need to build a websocket loop, stabilize a demo, and line up same-day outreach in 8 hours. Rank who should own it, who should support, and what the safest collaboration split is if someone burns out.";

export const ultraDeepPrompt =
  "We have one day to decide who among Shrey, Navilan, Amrith, and Nilesh should lead a websocket-driven product sprint, who should handle narrative and outreach, who should stay scoped to support, and what branch-level risks could derail us. Simulate multiple futures, include burnout risk, pressure failure modes, collaboration fragility, fallback if the lead stalls, and produce the final role split plus a concrete execution playbook that survives the highest-probability failure branches.";

export const workflowPresets: WorkflowPreset[] = [
  {
    label: "Team ranking",
    value: teamRankingPrompt,
    maxBranches: 1,
    maxSteps: 1,
    note: "Fastest live pass for judge demos and role ranking.",
  },
  {
    label: "Websocket sprint",
    value: websocketSprintPrompt,
    maxBranches: 2,
    maxSteps: 2,
    note: "Balanced depth for product plus outreach scenarios.",
  },
  {
    label: "Ultra deep",
    value: ultraDeepPrompt,
    maxBranches: 3,
    maxSteps: 3,
    note: "Full branch search with deeper failure-mode exploration.",
  },
];
