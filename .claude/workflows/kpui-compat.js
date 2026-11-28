export const meta = {
  name: 'kpui-compat',
  description: 'KelaPadUI: base-game (live and PTS), dependency and add-on conflict checks, each risk verified',
  whenToUse: 'Started by /kpui-compat. Args: { run, maxItems? }',
  phases: [
    { title: 'Scan', detail: 'compat_scan.py for live, PTS, add-ons, conflicts' },
    { title: 'Assess', detail: 'one analyst per item, refuter for breaking ones' },
    { title: 'Report', detail: 'compat.md' },
  ],
}

const ITEMS = {
  type: 'object',
  properties: {
    items: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          kind: { type: 'string', enum: ['game-live', 'game-pts', 'api-version', 'dependency', 'conflict'] },
          title: { type: 'string' },
          detail: { type: 'string' },
        },
        required: ['kind', 'title', 'detail'],
      },
    },
    summary: { type: 'string' },
  },
  required: ['items', 'summary'],
}
const RISK = {
  type: 'object',
  properties: {
    risk: { type: 'string', enum: ['breaks', 'watch', 'none'] },
    evidence: { type: 'string' },
    fix: { type: 'string' },
  },
  required: ['risk', 'evidence', 'fix'],
}
const VERDICT = {
  type: 'object',
  properties: { confirmed: { type: 'boolean' }, reason: { type: 'string' } },
  required: ['confirmed', 'reason'],
}

const run = args.run
const maxItems = args.maxItems || 12

phase('Scan')
// The scans are scripts; a cheap agent runs them and hands back only the items
// worth a look, so their JSON never reaches the main window.
const scan = await agent(
  `Run these from the add-on folder and read the JSON they write:\n` +
  `  python _tools/compat_scan.py all --out ${run}/compat-live.json\n` +
  `  python _tools/compat_scan.py game --branch pts --out ${run}/compat-pts.json\n` +
  `Return one item per: base-game file that changed a name we use or hook (game-live / game-pts, title = the file, ` +
  `detail = the names), each used name removed, a new API version (api-version), each dependency that changed version, ` +
  `is missing, or has members_not_found (dependency), and each shared hook, known clash, or name clash (conflict). ` +
  `Leave out items with nothing to check. Summary: one line per check.`,
  { agentType: 'kpui-scout', schema: ITEMS, label: 'scan' })
if (!scan) {
  return { status: 'failed', reason: 'The scans did not run.' }
}
let items = scan.items
if (items.length > maxItems) {
  log(`${items.length} items found; assessing the first ${maxItems}, the rest are listed in the report unassessed.`)
}
const assessed = items.slice(0, maxItems)

phase('Assess')
// Each item is assessed and, when it claims a break, independently refuted.
const results = await pipeline(assessed,
  item => agent(`Run folder: ${run}. Assess this compatibility item:\n${JSON.stringify(item, null, 1)}`,
    { agentType: 'kpui-compat-analyst', schema: RISK, label: `${item.kind}: ${item.title}`.slice(0, 60), phase: 'Assess' }),
  (risk, item) => {
    if (!risk || risk.risk !== 'breaks') {
      return { item, risk }
    }
    return agent(`Run folder: ${run}. Try to refute this claim that KelaPadUI breaks:\n${JSON.stringify({ item, risk }, null, 1)}`,
      { agentType: 'kpui-refuter', schema: VERDICT, label: `refute ${item.title}`.slice(0, 60), phase: 'Assess' })
      .then(v => ({ item, risk: v && v.confirmed ? risk : { ...risk, risk: 'watch', evidence: `${risk.evidence} (refuter: ${v ? v.reason : 'no answer'})` } }))
  })

phase('Report')
const summary = await agent(
  `Write ${run}/compat.md: the scan summary, then a table of items by risk (breaks, watch, none) with evidence and ` +
  `the fix, then the items not assessed. End with whether the baseline can be accepted (no "breaks" left). ` +
  `Answer with the table and that last line only.\n` +
  `${JSON.stringify({ summary: scan.summary, results: results.filter(Boolean), notAssessed: items.slice(maxItems) }, null, 1)}`,
  { agentType: 'kpui-judge', label: 'report' })

const breaks = results.filter(r => r && r.risk && r.risk.risk === 'breaks').length
return { status: 'done', run, report: `${run}/compat.md`, breaks, summary }
