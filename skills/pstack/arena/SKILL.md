---
name: arena
description: "Spawn N parallel candidates at the same task, pick a base, graft the strongest parts of the losers into it. Use for /arena, 'arena this', 'throw it in the arena', or when one attempt at a non-trivial artifact would lock in the wrong shape."
disable-model-invocation: true
---

# Arena

Open a todolist with one entry per phase (Frame, Fan out, Cross-judge, Pick, Graft, Verify) before launching anything.

## Phase A: Frame

Every candidate gets the same prompt, so the prompt is the contract.

1. State the artifact each candidate is producing.
2. Derive the rubric, 3-6 concrete gradeable criteria for what success looks like on *this* task. It is the picker's tool in Phase D. Candidates only see the task.
3. Use three OMP runners by default and never fewer than two. Omit model selection for every seat so all candidates inherit the current OMP policy. Model diversity is not required. Never read or write Cursor rules or translate Cursor model slugs.
4. Give each candidate its own writable output location. For repository work, use an OMP isolated worktree only when it contains the exact requested scope; otherwise have the coordinator create a complete disposable copy outside the source checkout. Copy the caller's staged, unstaged, and in-scope untracked changes into every location. Read and apply `skill://principle-separate-before-serializing-shared-state`. Candidates never write to the source checkout or another candidate's location.

## Phase B: Fan out

Start all candidates in one `task` call as fresh agents with `agent: "task"`. Give every candidate the same task and shared grounding, its own absolute output path, and instructions to produce the artifact plus a short rationale naming the alternatives it considered and rejected. Do not serialize independent candidates.

If a candidate produces no output, note the dropout. Continue when at least two candidates completed. Otherwise start one replacement with `agent: "task"`, the same task, and a new output location. After that replacement finishes, stop and report that Arena could not produce enough candidates to compare when the completed total is still below two; otherwise continue.

## Phase C: Cross-judge

After Phase B completes, start one fresh readonly reviewer. Give it the rubric and candidate paths, identified only by neutral labels. Omit model selection so the reviewer inherits OMP policy. The reviewer scores each candidate against every rubric criterion and recommends a base.

## Phase D: Pick a base

Read every candidate end to end before picking. Score each against the rubric criterion by criterion, not on holistic feel, and compare with the cross-judge. Agreement confirms the pick. Disagreement means the rubric or one judgment needs rechecking.

Pick the base a future maintainer can extend most easily without breaking invariants. When two are tied, prefer the cleaner boundary or smaller API.

## Phase E: Graft

Walk each losing candidate once more for what is worth porting into the base, usually one or two things per candidate. Read and apply `skill://principle-redesign-from-first-principles`, then fold each graft in by hand so the result stays coherent. Do not paste mechanically.

If the candidates converge on one shape, ship the consensus shape without a graft. If they diverge because Phase A was underspecified, reframe and rerun instead of averaging them.

## Phase F: Verify

Read and apply `skill://principle-prove-it-works`. Verify the synthesized artifact against the real task and rubric. If verification exposes a missed problem, either reframe or return to the candidate that already handled it. Do not hide the failure.

After verification, remove coordinator-created worktrees and disposable copies. Report any cleanup failure.

## Outputs

One synthesized artifact, with a short synthesis note naming the base and why, the cross-judge's verdict, each graft with its source candidate, what was rejected and why, convergence or dropouts, verification, and cleanup.
