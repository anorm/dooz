import type { Stage, StageCategory, Workflow } from '#lib/api/client.ts';

/** The board's columns: the stage categories, which all workflows share. */
export const CATEGORIES: { id: StageCategory; name: string }[] = [
	{ id: 'todo', name: 'To do' },
	{ id: 'in_progress', name: 'In progress' },
	{ id: 'done', name: 'Done' }
];

/** The stages an issue in the given stage can move to, in stage order. */
export function moveTargets(workflow: Workflow, from: string): Stage[] {
	const to = new Set(workflow.transitions.filter((t) => t.from === from).map((t) => t.to));
	return workflow.stages.filter((s) => to.has(s.id));
}

/**
 * The stages an issue in the given stage can move to, grouped by category:
 * on the board, each becomes a drop zone in its category's column. The
 * issue's own category is included, for moves between its stages.
 */
export function dropZones(workflow: Workflow, from: string): Map<StageCategory, Stage[]> {
	const zones = new Map<StageCategory, Stage[]>();
	for (const stage of moveTargets(workflow, from)) {
		zones.set(stage.category, [...(zones.get(stage.category) ?? []), stage]);
	}
	return zones;
}
