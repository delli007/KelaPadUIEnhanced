export const meta = {
  name: 'kpui-triage',
  description: 'KelaPadUI: classify open GitHub issues (ESOUI comments included) and suggest the next command',
  whenToUse: 'Started by /kpui-triage. Args: { run, issues: [{ number, title }], skipped? }',
  phases: [
    { title: 'Classify', detail: 'one Haiku triager per issue' },
    { title: 'Report', detail: 'triage.md' },
  ],
}

const TRIAGE = {
  type: 'object',
  properties: {
    number: { type: 'integer' },
    kind: { type: 'string', enum: ['bug', 'request', 'question', 'duplicate', 'not-actionable'] },
    area: { type: 'string' },
    severity: { type: 'string', enum: ['high', 'medium', 'low', 'n/a'] },
    duplicateOf: { type: 'string' },
    needsInfo: { type: 'boolean' },
    next: { type: 'string' },
    draftReply: { type: 'string' },
    reason: { type: 'string' },
  },
  required: ['number', 'kind', 'area', 'severity', 'needsInfo', 'next', 'reason'],
}

const issues = Array.isArray(args.issues) ? args.issues : []
if (!issues.length) {
  return { status: 'done', summary: 'No open issues to triage.' }
}
if (args.skipped) {
  log(`${args.skipped} more open issues were left for the next run.`)
}

phase('Classify')
const results = (await pipeline(issues,
  issue => agent(`Triage GitHub issue #${issue.number} (${issue.title}).`,
    { agentType: 'kpui-triager', schema: TRIAGE, label: `#${issue.number}`, phase: 'Classify' }))).filter(Boolean)

phase('Report')
const summary = await agent(
  `Write ${args.run}/triage.md: a table of these issues ranked by what to do first (high-severity bugs, then ` +
  `requests that are small, then the rest), each with its suggested next command, and the draft replies below ` +
  `the table marked "not posted". Then answer with the table only.\n${JSON.stringify(results, null, 1)}`,
  { agentType: 'kpui-judge', label: 'report' })

return { status: 'done', run: args.run, report: `${args.run}/triage.md`, issues: results.length, summary }
