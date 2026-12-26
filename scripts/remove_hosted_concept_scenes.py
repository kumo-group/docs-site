
#!/usr/bin/env python3
from pathlib import Path
import re
import tempfile
import traceback

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

FLOW = ROOT / "src/components/concept-animation/flow-presets.ts"
PRESETS = ROOT / "src/components/concept-animation/presets.ts"
INDEX = ROOT / "src/components/concept-animation/index.tsx"

def log(message):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def remove_once(source, pattern, name, flags=re.MULTILINE | re.DOTALL):
    updated, count = re.subn(pattern, "", source, count=1, flags=flags)
    if count:
        log(f"REMOVE {name}")
    else:
        log(f"SKIP {name}: already absent")
    return updated

def remove_scene(source, variable, name):
    pattern = (
        rf"^const {re.escape(variable)}: FlowScene = \{{\n"
        rf".*?^\}};\n"
    )
    return remove_once(source, pattern, name)

def main():
    LOG.write_text(
        "Remove unsupported hosted concept scenes\n"
        f"Repository: {ROOT}\n",
        encoding="utf-8",
    )

    for path in (FLOW, INDEX):
        if not path.is_file():
            raise RuntimeError(f"Required file missing: {path.relative_to(ROOT)}")

    originals = {}
    updates = {}
    deletions = set()

    try:
        flow = FLOW.read_text(encoding="utf-8")
        index = INDEX.read_text(encoding="utf-8")

        # Compute model and environment layers share their own constants.
        flow = remove_once(
            flow,
            r"^// Shared three-row band used by the model scene\.\n"
            r".*?"
            r"^// Device-flow pairing\.",
            "computeModel + envLayers and their private constants",
        )

        # Other unsupported hosted-service scenes.
        flow = remove_scene(
            flow, "githubConnection", "githubConnection"
        )
        flow = remove_scene(
            flow, "agentEnrollment", "agentEnrollment"
        )
        flow = remove_scene(
            flow, "composerDeployFlow", "composerDeployFlow"
        )
        flow = remove_scene(
            flow, "postgresPoolerPath", "postgresPoolerPath"
        )

        # Remove their public scene registrations.
        for name in (
            "compute-model",
            "env-layers",
            "github-connection",
            "agent-enrollment",
            "composer-deploy-flow",
            "postgres-pooler-path",
        ):
            flow = remove_once(
                flow,
                rf'^\s*"{re.escape(name)}":\s*[A-Za-z_$][\w$]*,\n',
                f"FLOW_SCENES[{name}]",
                re.MULTILINE,
            )

        # The two remaining token presets are both hosted deployment demos.
        # Remove the fallback implementation instead of leaving an empty registry.
        if PRESETS.exists():
            preset_text = PRESETS.read_text(encoding="utf-8")
            if '"compute-model": {' not in preset_text and '"github-connection": {' not in preset_text:
                log("SKIP presets.ts: hosted presets already absent")
            else:
                deletions.add(PRESETS)
                log("DELETE presets.ts: both presets describe hosted deployment")

        # Make ConceptAnimation a flow-scene-only component.
        new_index = '''import { FLOW_SCENES, type FlowName } from "./flow-presets";
import { FlowPlayer } from "./flow";

/**
 * Animated concept diagram.
 *
 * Each name maps to a serializable flow scene in flow-presets.ts.
 */
export function ConceptAnimation({ name }: { name: FlowName }) {
  return <FlowPlayer scene={FLOW_SCENES[name]} />;
}
'''
        if index != new_index:
            updates[INDEX] = new_index
            log("UPDATE index.tsx: remove obsolete token-preset fallback")
        else:
            log("SKIP index.tsx: already migrated")

        if flow != FLOW.read_text(encoding="utf-8"):
            updates[FLOW] = flow
        else:
            log("SKIP flow-presets.ts: already migrated")

        # Check that no removed scene names remain in the documentation.
        removed_names = (
            "compute-model",
            "env-layers",
            "github-connection",
            "agent-enrollment",
            "composer-deploy-flow",
            "postgres-pooler-path",
        )
        for base in (ROOT / "content",):
            if base.exists():
                for path in base.rglob("*"):
                    if path.is_file() and path.suffix in (".md", ".mdx", ".tsx", ".ts"):
                        content = path.read_text(encoding="utf-8")
                        for name in removed_names:
                            if name in content:
                                raise RuntimeError(
                                    f"Remaining reference {name!r} in "
                                    f"{path.relative_to(ROOT)}"
                                )

        # All transformations and reference checks passed. Apply atomically.
        touched = set(updates) | deletions
        for path in touched:
            originals[path] = path.read_bytes() if path.exists() else None

        for path, content in updates.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                delete=False,
            ) as tmp:
                tmp.write(content)
                temp_path = Path(tmp.name)
            temp_path.replace(path)

        for path in deletions:
            path.unlink(missing_ok=True)

        log("SUCCESS: hosted concept scenes removed")
        log("Changed files:")
        for path in sorted(touched):
            log(f"  {path.relative_to(ROOT)}")

    except Exception:
        log("ERROR: migration failed; rolling back")
        log(traceback.format_exc())

        for path, content in originals.items():
            if content is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(content)

        log("ROLLBACK complete")
        raise

if __name__ == "__main__":
    main()
