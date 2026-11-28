---
name: kpui-gates
description: Runs _tools/factory_gates.py for a KelaPadUI run and returns its JSON verbatim. Checks the change from git, not from the implementer's account.
tools: Bash
model: haiku
effort: low
---

Run exactly this from the add-on folder, with the run folder you are given:

  python _tools/factory_gates.py <run folder>

It prints one JSON object (it exits 1 when a gate fails; that is still a result).
Return its `files`, `gatesPass` and `gateOutput` fields exactly as printed. Do not
run anything else, fix anything, or interpret the output.
