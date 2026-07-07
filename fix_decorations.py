#!/usr/bin/env python3
"""Fix decorations.yaml: replace .husk sprite references with real sprites."""
import os

FILEPATH = r'C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable\mods\mw\sequences\decorations.yaml'
MOD_DIR = r'C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable\mods\mw'

assets = set()
for root, dirs, files in os.walk(MOD_DIR):
    for f in files:
        assets.add(f.lower())

def tileset_entry(files_dict):
    return {'type': 'tileset', 'files': files_dict}

def shp_entry(fname):
    return {'type': 'shp', 'file': fname}

# For tileset entries, use fallback to .tem if specific tileset doesn't exist
def make_tf(tem, win=None, sno=None, des=None, jun=None, interior=None):
    win = win or tem; sno = sno or tem; des = des or tem
    jun = jun or tem; interior = interior or tem
    return {
        'TEMPERAT': tem, 'WINTER': win, 'SNOW': sno,
        'DESERT': des, 'JUNGLE': jun, 'INTERIOR': interior
    }

HUSK_MAP = {
    # tc-cluster trees (use tc0x.shp which exists in mix files)
    'tc04.husk': shp_entry('tc04.shp'),
    'tc05.husk': shp_entry('tc05.shp'),
    'tc03.husk': shp_entry('tc03.shp'),
    'tc02.husk': shp_entry('tc02.shp'),
    'tc01.husk': shp_entry('tc01.shp'),
    # tanne trees t01-t06
    't01.husk': tileset_entry(make_tf('tanne1.tem', 'tanne1.win', 'tanne1.sno')),
    't02.husk': tileset_entry(make_tf('tanne2.tem', 'tanne2.win', 'tanne2.sno')),
    't03.husk': tileset_entry(make_tf('tanne3.tem', 'tanne3.win', 'tanne3.sno')),
    # t04.husk already correct (uses t04.des)
    't05.husk': tileset_entry(make_tf('tanne4.tem', 'tanne4.win', 'tanne4.sno')),
    't06.husk': tileset_entry(make_tf('tanne5.tem', 'tanne5.win', 'tanne5.sno')),
    # deciduous trees t07-t17
    't07.husk': tileset_entry(make_tf('tree11.tem', 'tree11.win', 'tree11.sno')),
    't08.husk': tileset_entry(make_tf('tree10.tem', 'tree10.win', 'tree10.sno', 'tree10.des')),
    # t09.husk already correct (uses t09.des), t18.husk already correct (uses t18.des)
    't10.husk': tileset_entry(make_tf('tree1.tem', 'tree1.win', 'tree1.sno')),
    't11.husk': tileset_entry(make_tf('tree2.tem', 'tree2.win', 'tree2.sno')),
    't12.husk': tileset_entry(make_tf('tree3.tem', 'tree3.win', 'tree3.sno')),
    't13.husk': tileset_entry(make_tf('tree4.tem', 'tree4.win', 'tree4.sno')),
    't14.husk': tileset_entry(make_tf('tree5.tem', 'tree5.win', 'tree5.sno')),
    't15.husk': tileset_entry(make_tf('tree6.tem', 'tree6.win', 'tree6.sno')),
    't16.husk': tileset_entry(make_tf('tree7.tem', 'tree7.win', 'tree7.sno')),
    't17.husk': tileset_entry(make_tf('tree8.tem', 'tree8.win', 'tree8.sno')),
}

# Missing v sprites - use v19.shp as substitute
V_MISSING = set()
for i in range(1, 24):
    for ext in ['.shp', '.tem', '.win', '.sno', '.des']:
        nm = f'v{i:02d}{ext}'
        if nm.lower() not in assets:
            V_MISSING.add(nm.lower())
print(f'V_MISSING: {sorted(V_MISSING)[:10]}...')

with open(FILEPATH, 'r', encoding='utf-8') as f:
    lines = f.readlines()

output = []
i = 0
current_actor = None
in_tileset_block = False

while i < len(lines):
    line = lines[i]
    stripped = line.rstrip()
    indent_tabs = len(stripped) - len(stripped.lstrip('\t'))
    content_part = stripped.lstrip('\t')

    # Track actor (indent 0, ends with :)
    if indent_tabs == 0 and content_part and content_part.endswith(':') and not content_part.startswith('#'):
        current_actor = content_part[:-1].strip()
        in_tileset_block = False

    # Track TilesetFilenames block
    if indent_tabs == 2:
        if content_part.startswith('TilesetFilenames:'):
            in_tileset_block = True
        elif content_part and not content_part.startswith('#'):
            in_tileset_block = False
    elif indent_tabs < 2:
        in_tileset_block = False

    # Fix Filename: at indent 2
    if indent_tabs == 2 and content_part.startswith('Filename:'):
        fn = content_part.split(':', 1)[1].strip()
        new_fn = None
        insert_tileset = None

        # Fix .husk filenames
        if fn.endswith('.husk'):
            if current_actor in HUSK_MAP:
                husk_info = HUSK_MAP[current_actor]
                if husk_info['type'] == 'shp':
                    new_fn = husk_info['file']
                elif husk_info['type'] == 'tileset':
                    insert_tileset = husk_info['files']
            else:
                # Unknown husk - use .shp equivalent
                base = fn[:-5]
                if (base + '.shp').lower() in assets:
                    new_fn = base + '.shp'
                elif (base + '.tem').lower() in assets:
                    new_fn = base + '.tem'
                else:
                    new_fn = 'v19.shp'

        # Fix missing v sprites
        elif fn.lower() in V_MISSING:
            new_fn = 'v19.shp'

        if insert_tileset:
            output.append('\t\tTilesetFilenames:')
            for ts, tsf in insert_tileset.items():
                output.append(f'\t\t\t{ts}: {tsf}')
            i += 1
            continue
        elif new_fn and new_fn != fn:
            output.append(f'\t\tFilename: {new_fn}')
            i += 1
            continue

    # Fix TilesetFilenames entries at indent 3
    if indent_tabs == 3 and in_tileset_block and ':' in content_part:
        key, val = content_part.split(':', 1)
        val = val.strip()
        if val.lower() in V_MISSING:
            output.append(f'\t\t\t{key.strip()}: v19.shp')
            i += 1
            continue

    output.append(line.rstrip('\n'))
    i += 1

new_content = '\n'.join(output)
with open(FILEPATH, 'w', encoding='utf-8', newline='\n') as f:
    f.write(new_content)

print('decorations.yaml fixed.')
