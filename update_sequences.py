#!/usr/bin/env python3
"""
Convert MW sequence files from 2018 to 2026 OpenRA format.
Old: sequenceName: spriteName (inline)
New: sequenceName:\n    Filename: spriteName.shp
Handles: UseTilesetExtension, TilesetOverrides, AddExtension
"""
import os
import re
import sys

TILESET_EXTENSIONS = {
    'TEMPERAT': '.tem',
    'WINTER': '.win',
    'SNOW': '.sno',
    'DESERT': '.des',
    'JUNGLE': '.jun',
    'INTERIOR': '.tem',
}

SEQ_DIR = r'C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable\mods\mw\sequences'


def get_indent_level(line):
    """Count leading tabs."""
    return len(line) - len(line.lstrip('\t'))


def process_file(filepath):
    with open(filepath, 'r', encoding='utf-8-sig', newline='') as f:
        content = f.read()

    lines = content.splitlines()
    output = []
    i = 0
    current_actor = None  # Track current actor image name

    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip('\t')
        indent = get_indent_level(line)

        # Detect actor-level lines (0 tabs, ends with colon, starts with letter/^)
        if indent == 0 and stripped and stripped.endswith(':') and not stripped.startswith('#'):
            actor_name = stripped[:-1].strip()
            if not actor_name.startswith('^') or True:  # track all including templates
                current_actor = actor_name
            output.append(line)
            i += 1
            continue

        # Detect sequence-level lines (1 tab, has a key: optional_value pattern)
        # But only at indent level 1 (inside an actor)
        if indent == 1 and stripped and not stripped.startswith('#'):
            m = re.match(r'^(\t)([A-Za-z0-9@_\-\.][^:]*?):\s*(.*?)\s*$', line)
            if m:
                tab, seq_name, inline_value = m.group(1), m.group(2).strip(), m.group(3).strip()

                # Skip special keys that are not sequences
                if seq_name in ('Inherits', 'Defaults'):
                    output.append(line)
                    i += 1
                    continue

                # Also skip lines that start with -
                if seq_name.startswith('-'):
                    output.append(line)
                    i += 1
                    continue

                # Collect children of this sequence (lines with 2+ tabs)
                children = []
                j = i + 1
                while j < len(lines):
                    child_line = lines[j]
                    child_indent = get_indent_level(child_line)
                    if child_indent < 2 or (child_indent == 0 and child_line.strip()):
                        break
                    children.append(child_line)
                    j += 1

                # Parse children flags
                use_tileset_ext = False
                use_tileset_code = False
                add_extension = True
                tileset_overrides = {}
                other_children = []

                k = 0
                while k < len(children):
                    child = children[k]
                    child_stripped = child.lstrip('\t')

                    if child_stripped.startswith('UseTilesetExtension:'):
                        val = child_stripped.split(':', 1)[1].strip().lower()
                        use_tileset_ext = val == 'true'
                        k += 1
                        continue
                    elif child_stripped.startswith('UseTilesetCode:'):
                        val = child_stripped.split(':', 1)[1].strip().lower()
                        use_tileset_code = val == 'true'
                        k += 1
                        continue
                    elif child_stripped.startswith('AddExtension:'):
                        val = child_stripped.split(':', 1)[1].strip().lower()
                        add_extension = val not in ('false', '0')
                        k += 1
                        continue
                    elif child_stripped.startswith('TilesetOverrides:'):
                        # Consume TilesetOverrides block (children at 3 tabs)
                        k += 1
                        while k < len(children):
                            ov = children[k]
                            ov_indent = get_indent_level(ov)
                            if ov_indent < 3:
                                break
                            ov_stripped = ov.lstrip('\t')
                            if ':' in ov_stripped:
                                kk, vv = ov_stripped.split(':', 1)
                                tileset_overrides[kk.strip()] = vv.strip()
                            k += 1
                        continue
                    else:
                        other_children.append(child)
                        k += 1

                # Determine sprite filename
                if inline_value:
                    sprite_name = inline_value
                elif current_actor:
                    sprite_name = current_actor.lstrip('^')
                else:
                    # Can't determine sprite name, leave as-is
                    output.append(line)
                    for c in children:
                        output.append(c)
                    i = j
                    continue

                # Skip template references
                if sprite_name.startswith('^'):
                    output.append(line)
                    for c in children:
                        output.append(c)
                    i = j
                    continue

                # Generate new sequence line (clear inline value)
                output.append(f'\t{seq_name}:')

                if use_tileset_ext or use_tileset_code:
                    # Generate TilesetFilenames block
                    output.append('\t\tTilesetFilenames:')
                    for tileset, ext in TILESET_EXTENSIONS.items():
                        eff_tileset = tileset_overrides.get(tileset, tileset)
                        eff_ext = TILESET_EXTENSIONS.get(eff_tileset, ext)
                        if use_tileset_code:
                            # Tileset code not common in MW, skip for now
                            output.append(f'\t\t\t{tileset}: {sprite_name}{eff_ext}')
                        else:
                            if add_extension:
                                output.append(f'\t\t\t{tileset}: {sprite_name}{eff_ext}')
                            else:
                                output.append(f'\t\t\t{tileset}: {sprite_name}')
                else:
                    # Simple Filename
                    if add_extension and not sprite_name.endswith('.shp') and '.' not in sprite_name:
                        filename = sprite_name + '.shp'
                    else:
                        filename = sprite_name
                    output.append(f'\t\tFilename: {filename}')

                # Add remaining children
                for c in other_children:
                    output.append(c)

                i = j
                continue

        output.append(line)
        i += 1

    new_content = '\n'.join(output)
    if not content.endswith('\n'):
        pass
    else:
        new_content += '\n'

    with open(filepath, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new_content)

    return True


def main():
    files = [f for f in os.listdir(SEQ_DIR) if f.endswith('.yaml')]
    for fname in sorted(files):
        fpath = os.path.join(SEQ_DIR, fname)
        print(f'Processing {fname}...')
        try:
            process_file(fpath)
        except Exception as e:
            print(f'  ERROR: {e}', file=sys.stderr)
            import traceback; traceback.print_exc()
    print('Done.')


if __name__ == '__main__':
    main()
