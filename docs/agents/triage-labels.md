# Triage Labels

The skills speak in terms of five canonical triage roles. This file maps those roles to the actual label strings used in this repo's issue tracker.

| Label in mattpocock/skills | Label in our tracker | Meaning                                  |
| -------------------------- | -------------------- | ---------------------------------------- |
| `needs-triage`             | `needs-triage`       | Maintainer needs to evaluate this issue  |
| `needs-info`               | `needs-info`         | Waiting on reporter for more information |
| `ready-for-agent`          | `ready-for-agent`    | Fully specified, ready for an AFK agent  |
| `ready-for-human`          | `ready-for-human`    | Requires human implementation            |

In this repo `ready-for-human` is a one-off ask of the owner: a spend to approve, a choice to make, a permission an agent was refused. A check only a person can make is not an issue: it is a row in `docs/manual-checks.md`, the list the owner runs before releases.
| `wontfix`                  | `wontfix`            | Will not be actioned                     |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding label string from this table.

This repo carries a **sixth** label the five roles have no room for: `spec`, for an issue that IS a spec (`docs/agents/issue-tracker.md:30`) or that needs a spec §11 decision before it can be built (#27 is one). An issue labelled `spec` never takes `ready-for-agent` — that label is a work order to a polling agent, and a spec is an input.

A **seventh** label, `product-decision`, marks an issue whose fix would change what a feature promises: it contradicts a line of the feature's brief or a principle in `designs/features/MAP.md`, or the brief is silent where there is a real choice to make (the test is in `designs/features/README.md`, "Who reads a brief, and when"). Such an issue never takes `ready-for-agent` and never enters a batch until the owner has answered it; triage adds one paragraph for the owner (what the brief says, what the issue wants, the options, a recommendation), and the owner's answer goes into the brief with its date before the issue is released.

Two more labels sit beside the roles: `ai-drafted` on every issue an agent creates, and `low-priority` on every agent-created issue that is not urgent (the test is in `docs/agents/issue-tracker.md`).

Edit the right-hand column to match whatever vocabulary you actually use.
