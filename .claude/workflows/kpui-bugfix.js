export const meta = {
  name: 'kpui-bugfix',
  description: 'KelaPadUI: fix one bug (an issue or a description) with blind multi-agent review',
  whenToUse: 'Started by /kpui-bugfix. Args: { run, task, issue? }',
  phases: [{ title: 'Fix', detail: 'kpui-build in bugfix mode' }],
}

phase('Fix')
const task = args.issue
  ? `Fix GitHub issue #${args.issue}${args.task ? `: ${args.task}` : ''}. Find the root cause before changing code.`
  : `Fix this bug: ${args.task}. Find the root cause before changing code.`
return await workflow('kpui-build', { run: args.run, task, mode: 'bugfix', issue: args.issue })
