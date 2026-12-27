import { FLOW_SCENES, type FlowName } from "./flow-presets";
import { FlowPlayer } from "./flow";

/**
 * Animated concept diagram.
 *
 * Each name maps to a serializable flow scene in flow-presets.ts.
 */
export function ConceptAnimation({ name }: { name: FlowName }) {
  return <FlowPlayer scene={FLOW_SCENES[name]} />;
}
