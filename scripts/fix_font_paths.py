
#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYOUT = ROOT / "src/app/layout.tsx"

FONT_FILES = [
    "dist/static/fonts/SoraVF-latin.woff2",
    "dist/static/fonts/MonaSansMonoVF.woff2",
    "dist/static/fonts/subsets/InterVariable-latin.woff2",
]

for relative in FONT_FILES:
    path = ROOT / "node_modules/@kumo-group/eclipse" / relative
    if not path.is_file():
        raise SystemExit(f"Font file not found: {path}")

content = LAYOUT.read_text()

replacements = {
    'require.resolve("@kumo-group/eclipse/fonts/SoraVF-latin.woff2")':
        '"../../node_modules/@kumo-group/eclipse/dist/static/fonts/SoraVF-latin.woff2"',
    'require.resolve("@kumo-group/eclipse/fonts/MonaSansMonoVF.woff2")':
        '"../../node_modules/@kumo-group/eclipse/dist/static/fonts/MonaSansMonoVF.woff2"',
    '../../../../packages/eclipse/src/static/fonts/subsets/InterVariable-latin.woff2':
        '../../node_modules/@kumo-group/eclipse/dist/static/fonts/subsets/InterVariable-latin.woff2',
}

for old, new in replacements.items():
    if old not in content:
        raise SystemExit(f"Expected source not found; no changes written:\n{old}")

updated = content
for old, new in replacements.items():
    updated = updated.replace(old, new)

LAYOUT.write_text(updated)
print("Updated font paths in src/app/layout.tsx")
