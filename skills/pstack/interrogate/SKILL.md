---
name: interrogate
description: "Use for \"interrogate\", \"adversarial review\", \"multi-model review\", \"challenge this\", \"stress test this code\", \"find blind spots\", or \"tear this apart\". Adversaries try to break a change or design, and only findings proven by a run survive."
disable-model-invocation: true
---

# Interrogate

Adversaries try to break a change or a design. A finding survives only when a run proves it. Report the findings. Do not apply fixes.

Before framing the run, read `skill://in-your-own-words` and `skill://arena` by their exact installed names.

## Frame

The scope is what the user names. Otherwise it is the branch diff from its merge base with the base branch, through the working tree. Apply `skill://in-your-own-words` to state the intent from the user's message, the commits, and the PR description. Ask the user when the intent is unclear.

## Fan out

Run Phase A steps 3 and 4 and Phase B of `skill://arena`, with three changes. The runners are three adversaries by default and never fewer than two. Copy the scope's uncommitted changes into each worktree or disposable copy. Spawn every adversary as a fresh OMP agent with `agent: "task"`. In place of the Arena task and rationale, give every adversary the same scope, intent, and this brief:

> Break this change. Prove each finding with a run against the real code, such as a failing test, a repro script, or command output that shows the wrong behavior. For a design or plan, run a prototype or probe the current tree. Keep repros in your own workspace. Report each finding with a title, the exact command, the output it printed, and the output the intent requires. Leave out anything you did not run. That covers style, naming, structure, and risks that need a future change to matter. No findings is a valid result.

Omit model selection so every adversary inherits the current OMP policy.

## Verify

Verify each finding per Arena Phase F by rerunning its command from the same frozen scope, outside every adversary workspace. Keep a finding when the output shows the failure and the failure breaks the intent. Drop the rest. Merge findings that share a root cause.

Skip Arena Phases C, D, and E. Adversaries find different failures, so the verdict keeps every verified finding, not one adversary's list. Clean up the adversary and verification workspaces after rerunning the findings.

## Output

- **Intent**: the restatement.
- **Findings**: for each verified finding, the command, its output, how it breaks the intent, and the adversaries that found it. Say "no verified findings" when none survive.
- **Dropped**: for each adversary, the count of dropped findings and why.
