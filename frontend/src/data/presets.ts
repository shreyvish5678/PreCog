export type WorkflowPreset = {
  label: string;
  value: string;
  maxBranches: number;
  maxSteps: number;
  note: string;
};

export const teamRankingPrompt =
  "based on this who would u suggest this task too rank, how would you do collorbation if needed. (you dont need to use all 4 but if it works uc an use all 4)";

export const consumerLaunchPrompt =
  "We need to launch an AI college application coach in 36 hours, line up outreach to students and counselors, and keep the first release narrow enough to actually ship. Rank who should lead, who should support, and what the safest collaboration split is if someone burns out or loses focus.";

export const ultraDeepPrompt =
  "We have 36 hours to decide who among Shrey, Navilan, Amrith, and Nilesh should lead an AI college application coach launch, who should own user research with students and counselors, who should carry narrative and outreach, and who should stay tightly scoped to implementation support if useful. Simulate multiple futures, include burnout risk, indecision, ego clashes, weak interviews, distribution failure, and overbuilding. Produce the final role split, collaboration structure, and the execution playbook that survives the highest-probability failure branches.";

export const workflowPresets: WorkflowPreset[] = [
  {
    label: "Team ranking",
    value: teamRankingPrompt,
    maxBranches: 1,
    maxSteps: 1,
    note: "Fastest live pass for judge demos and role ranking.",
  },
  {
    label: "Launch plan",
    value: consumerLaunchPrompt,
    maxBranches: 2,
    maxSteps: 2,
    note: "Balanced depth for product, research, and outreach scenarios.",
  },
  {
    label: "Ultra deep",
    value: ultraDeepPrompt,
    maxBranches: 3,
    maxSteps: 3,
    note: "Full branch search with deeper failure-mode exploration.",
  },
];
