export const meta = {
  name: 'kpui-build',
  description: 'KelaPadUI: scout, route, plan, implement with gates, blind review, refute, loop, summarise',
  whenToUse: 'Run by /kpui-bugfix and /kpui-feature. Args: { run, task, mode, issue?, phase?, route?, skipScout?, planExists? }',
  phases: [
    { title: 'Scout', detail: 'context.md and difficulty' },
    { title: 'Plan', detail: 'plan.md for M and L work' },
    { title: 'Build', detail: 'implement, then check the gates from git' },
    { title: 'Review', detail: 'blind reviewers, then refuters' },
    { title: 'Report', detail: 'summary, release note and the in-game checklist' },
  ],
}

// Contract and limits: .claude/factory/README.md and routing.md.
const MAX_ROUNDS = 3
const run = args.run
const task = args.task
const mode = args.mode || 'bugfix'
if (!run || !task) {
  return { status: 'failed', reason: 'kpui-build needs args.run and args.task' }
}

const ROUTE = {
  type: 'object',
  properties: {
    difficulty: { type: 'string', enum: ['S', 'M', 'L'] },
    risks: { type: 'array', items: { type: 'string' } },
    reason: { type: 'string' },
  },
  required: ['difficulty', 'risks', 'reason'],
}
const IMPL = {
  type: 'object',
  properties: {
    checklist: { type: 'array', items: { type: 'string' } },
    notes: { type: 'string' },
  },
  required: ['checklist'],
}
// What actually changed and whether the gates pass, from git and the scripts
// (_tools/factory_gates.py), never from the implementer's own account.
const GATES = {
  type: 'object',
  properties: {
    files: { type: 'array', items: { type: 'string' } },
    gatesPass: { type: 'boolean' },
    gateOutput: { type: 'string' },
  },
  required: ['files', 'gatesPass', 'gateOutput'],
}
const FINDING = {
  type: 'object',
  properties: {
    file: { type: 'string' },
    line: { type: 'integer' },
    claim: { type: 'string' },
    evidence: { type: 'string' },
    severity: { type: 'string', enum: ['important', 'nit'] },
  },
  required: ['file', 'line', 'claim', 'evidence', 'severity'],
}
const FINDINGS = {
  type: 'object',
  properties: { findings: { type: 'array', items: FINDING } },
  required: ['findings'],
}
const VERDICT = {
  type: 'object',
  properties: { confirmed: { type: 'boolean' }, reason: { type: 'string' } },
  required: ['confirmed', 'reason'],
}

const taskLine = `Run folder: ${run}. Mode: ${mode}. Task: ${task}` +
  (args.issue ? ` (GitHub issue #${args.issue}: read it with gh issue view ${args.issue})` : '') +
  (args.phase ? ` This run builds phase ${args.phase} of ${run}/plan.md only.` : '')

// ---------------------------------------------------------------- scout and route
phase('Scout')
if (!args.skipScout) {
  await agent(`${taskLine}\nWrite ${run}/context.md as your instructions describe.`,
    { agentType: 'kpui-scout', label: 'scout' })
}
const route = args.route || await agent(`${taskLine}\nRate the task in ${run}/context.md.`,
  { agentType: 'kpui-router', schema: ROUTE, label: 'route' })
if (!route) {
  return { status: 'failed', reason: 'routing failed' }
}
const deep = route.difficulty === 'L'
// The agent files name Sonnet; large work gets Opus here.
const OPUS_HIGH = { model: 'opus', effort: 'high' }
log(`Difficulty ${route.difficulty}; risks: ${route.risks.join(', ') || 'none'}. ${route.reason}`)

// ---------------------------------------------------------------- plan
phase('Plan')
if (route.difficulty !== 'S' && !args.planExists) {
  await agent(`${taskLine}\nWrite ${run}/plan.md from ${run}/context.md.`,
    { agentType: 'kpui-planner', ...(deep ? OPUS_HIGH : {}), label: deep ? 'plan (Opus)' : 'plan' })
}

// ---------------------------------------------------------------- build, review, loop
// The correctness reviewer is the other model family from the implementer, so
// the two do not share blind spots.
const implementer = deep ? 'opus' : 'sonnet'
const correctness = deep ? { model: 'sonnet', effort: 'high' } : { model: 'opus', effort: 'medium' }
const implEffort = route.difficulty === 'S' ? 'medium' : 'high'

const key = f => `${f.file}:${f.line}:${f.claim.slice(0, 60)}`
let pending = []
let impl = null
let gates = null
let status = 'done'
let reason = 'No confirmed findings.'
const rounds = []
const nits = []
const seenImportant = new Set()

for (let round = 1; round <= MAX_ROUNDS; round++) {
  phase('Build')
  const fixText = pending.length
    ? `\nFix these confirmed review findings, and nothing else:\n${JSON.stringify(pending, null, 1)}`
    : ''
  impl = await agent(`${taskLine}${fixText}`,
    { agentType: 'kpui-implementer', model: implementer, effort: implEffort, schema: IMPL, label: `implement r${round}` })
  if (!impl) {
    status = 'escalate'
    reason = 'The implementer did not finish.'
    break
  }
  gates = await agent(`Run folder: ${run}`, { agentType: 'kpui-gates', schema: GATES, label: `gates r${round}` })
  if (!gates) {
    status = 'escalate'
    reason = 'The gates check did not finish.'
    break
  }
  if (!gates.files.length) {
    status = 'escalate'
    reason = 'The implementer changed no files.'
    break
  }
  if (!gates.gatesPass) {
    const gateKey = `gates:${gates.gateOutput.slice(-200)}`
    if (round === MAX_ROUNDS || seenImportant.has(gateKey)) {
      status = 'escalate'
      reason = `The gates fail: ${gates.gateOutput}`
      break
    }
    seenImportant.add(gateKey)
    pending = [{ file: 'gates', line: 0, claim: 'The audit or lua_names fails', evidence: gates.gateOutput, severity: 'important' }]
    log(`Round ${round}: the gates fail; sending their output back to the implementer.`)
    continue
  }

  phase('Review')
  const reviewers = [
    { agentType: 'kpui-review-correctness', ...correctness, label: 'correctness' },
    { agentType: 'kpui-review-conventions', label: 'conventions' },
  ]
  const stringsChanged = gates.files.some(f => /kpui_lang[\\/]en\.lua$/.test(f)) || route.risks.includes('strings')
  if (stringsChanged) {
    reviewers.push({ agentType: 'kpui-review-l10n', label: 'strings' })
  }
  // Each reviewer's important findings go to a refuter as soon as that reviewer
  // finishes; nits are only listed, never refuted or fixed (they cost a round).
  const perReviewer = await pipeline(reviewers,
    r => agent(`Run folder: ${run}. Review the change listed in ${run}/changes.txt (what was asked: ${run}/plan.md or ${run}/context.md).`,
      { ...r, schema: FINDINGS, label: `${r.label} r${round}`, phase: 'Review' }),
    result => {
      const findings = result ? result.findings : []
      findings.filter(f => f.severity !== 'important').forEach(f => nits.push(f))
      return parallel(findings.filter(f => f.severity === 'important').map(f => () =>
        agent(`Run folder: ${run}. Try to refute this finding:\n${JSON.stringify(f, null, 1)}`,
          { agentType: 'kpui-refuter', schema: VERDICT, label: `refute ${f.file}:${f.line}`, phase: 'Review' })
          .then(v => (v && v.confirmed ? f : null))))
    })
  const confirmed = perReviewer.filter(Boolean).flat().filter(Boolean)
  rounds.push({ round, files: gates.files, confirmed: confirmed.length })
  log(`Round ${round}: ${confirmed.length} confirmed important finding(s), ${nits.length} nit(s) so far.`)
  if (!confirmed.length) {
    status = 'done'
    reason = 'No confirmed important findings.'
    break
  }
  // The same finding surviving a fix round means the loop is not converging.
  const repeated = confirmed.filter(f => seenImportant.has(key(f)))
  if (repeated.length) {
    status = 'escalate'
    reason = `A finding survived a fix: ${repeated.map(f => `${f.file}:${f.line} ${f.claim}`).join('; ')}`
    pending = confirmed
    break
  }
  confirmed.forEach(f => seenImportant.add(key(f)))
  pending = confirmed
  if (round === MAX_ROUNDS) {
    status = 'escalate'
    reason = `Important findings remain after ${MAX_ROUNDS} rounds.`
  }
}

// ---------------------------------------------------------------- report
phase('Report')
const data = {
  task, mode, issue: args.issue || null, phase: args.phase || null, route,
  models: { implementer, correctness: correctness.model, implEffort },
  status, reason, rounds,
  files: gates ? gates.files : [],
  gates: gates ? gates.gateOutput : null,
  openFindings: status === 'done' ? [] : pending,
  nits: nits.map(n => `${n.file}:${n.line} ${n.claim}`),
  checklist: impl ? impl.checklist : [],
  implementerNotes: impl ? impl.notes || '' : '',
}
const OUTCOME = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    releaseNote: { type: 'string' },
    checklist: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'releaseNote', 'checklist'],
}
const outcome = await agent(
  `Summarise this run. Return:\n` +
  `- summary: at most 8 lines (status, files changed, gate results, open findings if any).\n` +
  `- releaseNote: one changelog bullet for players in the voice of changelog.txt: short, friendly, ` +
  `names the area of the game, no file or function names, no leading "- ". Empty when nothing ` +
  `players see changed or when status is not done.\n` +
  `- checklist: the in-game test steps, at most 6, each one line.\n` +
  `${JSON.stringify(data, null, 1)}`,
  { agentType: 'kpui-judge', schema: OUTCOME, label: 'summary' })

return {
  status, reason, run, difficulty: route.difficulty, files: data.files,
  summary: outcome ? outcome.summary : `${status}: ${reason}`,
  releaseNote: outcome && status === 'done' ? outcome.releaseNote : '',
  checklist: outcome ? outcome.checklist : data.checklist,
}
