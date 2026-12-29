# Routing: difficulty, risk tags, models

## Difficulty

| Rating | When |
| --- | --- |
| S | One file; no UI, hooks, saved variables, settings, or strings. |
| M | Several files, or a new setting or `en.lua` string, or any risk tag. |
| L | A new screen or page, a new hook, a dialog, a saved-variables shape change, a new add-on integration, or more than about 300 changed lines. |

## Risk tags (each makes the work at least M)

These areas shipped real bugs before; the reviewers look harder at them.

| Tag | Covers |
| --- | --- |
| `dialog` | Anything opening or registering a gamepad dialog (`KelaPadUI.RegisterGamepadDialog`, queueing) |
| `hook` | `SecurePostHook`, `ZO_PreHook`, keybind or scene callbacks |
| `savedvars` | Anything written to `KelaPadUIEnhanced_SV` or the settings tables |
| `libcombat` | LibCombat callbacks, the fight object, the Fight Stats tally |
| `sheet` | `kpui_core/kpui_gamepad_sheet.lua` and its text measuring |
| `strings` | New or changed `en.lua` text |
| `optional-addon` | Any optional add-on or library global |

## Models and effort

The agent files hold the defaults; `kpui-build.js` and `kpui-feature.js` override them for L work.

| Role | Agent | Model | Effort |
| --- | --- | --- | --- |
| Scout | `kpui-scout` | Haiku | low |
| Router, triage | `kpui-router`, `kpui-triager` | Haiku | low |
| Planner | `kpui-planner` | Sonnet; Opus for L | medium; high for L |
| Implementer | `kpui-implementer` | Sonnet; Opus for L | medium for S, high for M and L |
| Correctness review | `kpui-review-correctness` | the one the implementer was not | medium for Opus, high for Sonnet |
| Conventions review | `kpui-review-conventions` | Haiku | low |
| Strings review | `kpui-review-l10n` | Haiku | low |
| Refuter | `kpui-refuter` | Sonnet | medium |
| Gates check | `kpui-gates` (runs `_tools/factory_gates.py`) | Haiku | low |
| Judge | `kpui-judge` | Sonnet | low |
| Compatibility analyst | `kpui-compat-analyst` | Sonnet | medium |

Limits per run: about 8 agents for a build round, 3 review rounds, 5 gate rounds.
