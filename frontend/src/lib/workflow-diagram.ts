import type { Workflow } from '#lib/api/client.ts';

// Category colours, the same as the StageCategory labels.
const CLASSES = `
    classDef todo fill:#f0eef5,stroke:#c9c3d7,color:#463f5b
    classDef in_progress fill:#eee6fe,stroke:#c4aefc,color:#5e30d9
    classDef done fill:#5e30d9,stroke:#4c27af,color:#ffffff
    classDef current stroke:#fdc656,stroke-width:4px,font-weight:bold`;

/** The marker before the current stage's name, so it isn't shown by colour alone. */
export const CURRENT_MARKER = '●';

/**
 * Mermaid flowchart source for a workflow. Node ids are s0, s1, … so stage ids
 * need no escaping; names are escaped. A transition that goes both ways is
 * drawn as one double-headed arrow. The stage with id current, if any, is
 * highlighted and marked.
 */
export function workflowFlowchart(workflow: Workflow, current?: string): string {
	const node = new Map(workflow.stages.map((s, i) => [s.id, `s${i}`]));
	const lines = ['flowchart TD'];
	for (const stage of workflow.stages) {
		const name = stage.id === current ? `${CURRENT_MARKER} ${stage.name}` : stage.name;
		lines.push(`    ${node.get(stage.id)}("${escape(name)}"):::${stage.category}`);
	}
	if (current && node.has(current)) lines.push(`    class ${node.get(current)} current`);
	const key = (from: string, to: string) => `${from}\u0000${to}`;
	const pairs = new Set(workflow.transitions.map((t) => key(t.from, t.to)));
	const drawn = new Set<string>();
	for (const t of workflow.transitions) {
		if (drawn.has(key(t.from, t.to))) continue;
		const arrow = pairs.has(key(t.to, t.from)) ? '<-->' : '-->';
		lines.push(`    ${node.get(t.from)} ${arrow} ${node.get(t.to)}`);
		drawn.add(key(t.from, t.to)).add(key(t.to, t.from));
	}
	return lines.join('\n') + CLASSES;
}

/** Mermaid entity codes for the characters that would break a quoted label. */
function escape(text: string): string {
	return text.replace(/[#"<>&]/g, (c) => `#${c.charCodeAt(0)};`);
}
