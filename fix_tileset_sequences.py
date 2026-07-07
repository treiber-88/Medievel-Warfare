#!/usr/bin/env python3
"""
Second-pass fix: convert Filename: x.shp → TilesetFilenames for actors
where Defaults: UseTilesetExtension: true and x.shp doesn't exist but x.tem does.
"""
import os
import re

SEQ_DIR = r'C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable\mods\mw\sequences'
MOD_DIR = r'C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable\mods\mw'

TILESET_EXTENSIONS = {
    'TEMPERAT': '.tem',
    'WINTER': '.win',
    'SNOW': '.sno',
    'DESERT': '.des',
    'JUNGLE': '.jun',
    'INTERIOR': '.tem',
}

# Build a lookup set of all existing sprite files in the mod
def build_asset_set():
    assets = set()
    for root, dirs, files in os.walk(MOD_DIR):
        for fname in files:
            assets.add(fname.lower())
    return assets

ASSETS = build_asset_set()

def sprite_exists(name):
    return name.lower() in ASSETS

def find_tileset_files(base):
    """Return dict of tileset→filename for existing tileset files, or empty if none."""
    result = {}
    for tileset, ext in TILESET_EXTENSIONS.items():
        candidate = base + ext
        if sprite_exists(candidate):
            result[tileset] = candidate
    return result

def get_indent_level(line):
    return len(line) - len(line.lstrip('\t'))


def process_file(filepath):
    with open(filepath, 'r', encoding='utf-8-sig', newline='') as f:
        content = f.read()

    lines = content.splitlines()
    output = []
    i = 0
    current_actor = None
    actor_defaults = {}  # per-actor: {use_tileset_ext, tileset_overrides}

    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip()
        indent = get_indent_level(line)
        content_part = line.lstrip('\t').rstrip()

        # Detect actor-level (indent 0)
        if indent == 0 and content_part and content_part.endswith(':') and not content_part.startswith('#'):
            current_actor = content_part[:-1].strip()
            actor_defaults = {}
            output.append(line)
            i += 1
            continue

        # Detect Defaults: block at indent 1
        if indent == 1 and content_part.startswith('Defaults:'):
            # Parse Defaults block children (indent 2)
            actor_defaults = {}
            output.append(line)
            i += 1
            use_tileset_ext = False
            tileset_overrides = {}
            # Consume children
            while i < len(lines):
                child = lines[i]
                child_indent = get_indent_level(child)
                child_content = child.lstrip('\t').rstrip()
                if child_indent < 2:
                    break
                if child_indent == 2:
                    if child_content.startswith('UseTilesetExtension:'):
                        val = child_content.split(':', 1)[1].strip().lower()
                        use_tileset_ext = val == 'true'
                        # Don't output this line (will be obsolete)
                        i += 1
                        continue
                    elif child_content.startswith('TilesetOverrides:'):
                        # Consume TilesetOverrides sub-block
                        output.append(child)
                        i += 1
                        while i < len(lines):
                            ov = lines[i]
                            ov_indent = get_indent_level(ov)
                            if ov_indent < 3:
                                break
                            ov_content = ov.lstrip('\t').rstrip()
                            if ':' in ov_content:
                                kk, vv = ov_content.split(':', 1)
                                tileset_overrides[kk.strip()] = vv.strip()
                            output.append(ov)
                            i += 1
                        continue
                    else:
                        output.append(child)
                        i += 1
                        continue
                else:
                    output.append(child)
                    i += 1
            actor_defaults = {
                'use_tileset_ext': use_tileset_ext,
                'tileset_overrides': tileset_overrides,
            }
            continue

        # Detect Filename: at indent 2 (child of a sequence at indent 1)
        if indent == 2 and content_part.startswith('Filename:'):
            use_tileset = actor_defaults.get('use_tileset_ext', False)
            if use_tileset:
                filename_val = content_part.split(':', 1)[1].strip()
                # Remove comment
                if '#' in filename_val:
                    filename_val = filename_val.split('#')[0].strip()
                # Check if .shp doesn't exist but tileset files do
                if filename_val.endswith('.shp'):
                    base = filename_val[:-4]
                    if not sprite_exists(filename_val):
                        tileset_files = find_tileset_files(base)
                        if tileset_files:
                            # Convert to TilesetFilenames
                            output.append('\t\tTilesetFilenames:')
                            overrides = actor_defaults.get('tileset_overrides', {})
                            for tileset, ext in TILESET_EXTENSIONS.items():
                                eff_tileset = overrides.get(tileset, tileset)
                                eff_ext = TILESET_EXTENSIONS.get(eff_tileset, ext)
                                candidate = base + eff_ext
                                if not sprite_exists(candidate):
                                    # Fall back to TEMPERAT
                                    candidate = base + '.tem'
                                    if not sprite_exists(candidate):
                                        # Fall back to any available
                                        candidate = next(iter(tileset_files.values()), filename_val)
                                output.append(f'\t\t\t{tileset}: {candidate}')
                            i += 1
                            continue
            output.append(line)
            i += 1
            continue

        output.append(line)
        i += 1

    new_content = '\n'.join(output)
    if content.endswith('\n'):
        new_content += '\n'

    with open(filepath, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new_content)


def main():
    files = [f for f in os.listdir(SEQ_DIR) if f.endswith('.yaml')]
    for fname in sorted(files):
        fpath = os.path.join(SEQ_DIR, fname)
        print(f'Processing {fname}...')
        try:
            process_file(fpath)
        except Exception as e:
            print(f'  ERROR: {e}')
            import traceback; traceback.print_exc()
    print('Done.')


if __name__ == '__main__':
    main()
