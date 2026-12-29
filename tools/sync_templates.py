"""Copy ``docs/templates.json`` to the sibling PySide6 repo, keeping only the wrapper fields.

    python tools/sync_templates.py            # 同步
    python tools/sync_templates.py --check    # 只比对，不一致返回 1

One document drives both packages: every ``templates`` entry (and ``BLUEPRINT_EXAMPLE``)
must be byte-identical, only ``generated_by`` / ``how_to`` may differ. ``pulse-widgets``
ships its own copy so it stays installable on its own; that copy is what this script writes.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs' / 'templates.json'
TARGET = ROOT / 'pulse-widgets' / 'docs' / 'templates.json'

TARGET_WRAPPER = {
    'generated_by': 'pulse-widgets docs/templates.json (same spec as pulseui, both packages build it)',
    'how_to': {
        'build': 'from pulsewidgets import buildFromBlueprint; win = buildFromBlueprint(spec)',
        'code': 'exportBlueprintPython(spec) returns a runnable .py source (spec + buildFromBlueprint call)',
        'customize': 'populateBlueprint(win, spec) fills a built shell with commands, pages, menus, panels',
        'shells': ('host=paged host / panel=single station / menu=menu bar / toolbar=tool bar / '
                   'dock=docking workbench / studio=toolbox+canvas+panels / tray=tray resident'),
        'same_spec': ('Same document as pulse-ui-pyqt docs/templates.json: one file, both packages '
                      '(swap the import name only).'),
        'layout_rule': ('industrial three bands: KPI row (min_height ~176) -> main area '
                        '(stretch waveform/trend + right verdict/load column) -> status bar; '
                        'cards use fill: True and size keys inside the card'),
    },
}

PAYLOAD_KEYS = ('templates', 'widgets', 'example')


def payload(doc: dict) -> dict:
    return {key: doc[key] for key in PAYLOAD_KEYS if key in doc}


def render(doc: dict) -> str:
    merged = {**doc, **TARGET_WRAPPER}
    return json.dumps(merged, ensure_ascii=False, indent=2) + '\n'


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='只比对，不写文件')
    args = parser.parse_args(argv)

    source = json.loads(SOURCE.read_text(encoding='utf-8'))
    text = render(source)

    if args.check:
        if not TARGET.exists():
            print(f'missing {TARGET}')
            return 1
        current = json.loads(TARGET.read_text(encoding='utf-8'))
        if payload(current) == payload(source):
            print(f'ok {TARGET.name} payload matches ({len(source.get("templates", []))} templates)')
            return 0
        print('drift: sibling spec differs from docs/templates.json')
        return 1

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(text, encoding='utf-8', newline='\n')
    print(f'wrote {TARGET} ({len(text) / 1024:.0f} KB, {len(source.get("templates", []))} templates)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
