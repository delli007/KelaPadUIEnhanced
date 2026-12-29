export const meta = {
  name: 'kpui-feature',
  description: 'KelaPadUI: plan a feature for approval, or build one approved phase with blind review',
  whenToUse: 'Started by /kpui-feature. Args: { run, task, stage: "plan" | "build", phase?, route? }',
  phases: [
    { title: 'Plan', detail: 'scout, route, plan.md with phases' },
    { title: 'Build', detail: 'kpui-build for one phase' },
  ],
}

const PLAN = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    phases: {
      type: 'array',
      items: {
        type: 'object',
        properties: { n: { type: 'integer' }, title: { type: 'string' }, scope: { type: 'string' } },
        required: ['n', 'title', 'scope'],
      },
    },
    openQuestions: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'phases', 'openQuestions'],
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

if (!args.run || !args.task) {
  return { status: 'failed', reason: 'kpui-feature needs args.run and args.task' }
}

if ((args.stage || 'plan') === 'plan') {
  // Planning only: the user approves plan.md before anything is built.
  phase('Plan')
  const line = `Run folder: ${args.run}. Mode: feature. Task: ${args.task}`
  await agent(`${line}\nWrite ${args.run}/context.md as your instructions describe.`, { agentType: 'kpui-scout', label: 'scout' })
  const route = await agent(`${line}\nRate the task in ${args.run}/context.md.`, { agentType: 'kpui-router', schema: ROUTE, label: 'route' })
  // A feature always gets a plan; a large one gets the Opus planner.
  const plan = await agent(
    `${line}\nWrite ${args.run}/plan.md from ${args.run}/context.md, split into phases that can each be tested in game, ` +
    'then return its summary, phases and open questions.',
    { agentType: 'kpui-planner', ...(route && route.difficulty === 'L' ? { model: 'opus', effort: 'high' } : {}), schema: PLAN, label: 'plan' })
  return { status: 'planned', run: args.run, plan: `${args.run}/plan.md`, route, ...(plan || {}) }
}

// Build one approved phase. The plan exists and the user approved it.
phase('Build')
return await workflow('kpui-build', {
  run: args.run,
  task: args.task,
  mode: 'feature',
  phase: args.phase || 1,
  route: args.route,
  skipScout: true,
  planExists: true,
})
