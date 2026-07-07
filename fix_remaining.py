#!/usr/bin/env python3
"""
Fix remaining missing sprite issues:
1. corrupt1.shp -> corrupt1.tem (resources.yaml)
2. tc04.shp/tc05.shp/tc03.shp -> TilesetFilenames with tc0x.tem (decorations.yaml)
3. tc0x.des not found -> fallback to tc0x.tem for DESERT tileset
4. tree husk Start: N>0 and Length: N>1 -> Start: 0, Length: 1 for single-frame sprites
5. maple4.tem husk Start: 2 -> Start: 0 (maple might be multi-frame but safer to use 0)
"""
import os, re

SEQ_DIR = r'C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable\mods\mw\sequences'

TILESET_EXTS_SAFE = {
    'TEMPERAT': '.tem', 'WINTER': '.win', 'SNOW': '.sno',
    'DESERT': '.tem',  # fallback: use .tem for DESERT if .des doesn't exist
    'JUNGLE': '.tem', 'INTERIOR': '.tem'
}

# tc0x tileset mapping - use .tem for DESERT since .des doesn't exist
TC_TILESET_MAP = {
    'tc04.shp': 'tc04', 'tc05.shp': 'tc05', 'tc03.shp': 'tc03',
    'tc02.shp': 'tc02', 'tc01.shp': 'tc01',
}

# Single-frame tileset sprites: any Start > 0 or Length > 1 should be clamped to Start:0 Length:1
SINGLE_FRAME_TREE_SPRITES = {
    'tree1.tem', 'tree1.win', 'tree1.sno',
    'tree2.tem', 'tree2.win', 'tree2.sno',
    'tree3.tem', 'tree3.win', 'tree3.sno',
    'tree4.tem', 'tree4.win', 'tree4.sno',
    'tree5.tem', 'tree5.win', 'tree5.sno',
    'tree6.tem', 'tree6.win', 'tree6.sno',
    'tree7.tem', 'tree7.win', 'tree7.sno',
    'tree8.tem', 'tree8.win', 'tree8.sno',
    'tree9.tem', 'tree9.win', 'tree9.sno',
    'tree10.tem', 'tree10.win', 'tree10.sno', 'tree10.des',
    'tree11.tem', 'tree11.win', 'tree11.sno',
    'tanne1.tem', 'tanne1.win', 'tanne1.sno',
    'tanne2.tem', 'tanne2.win', 'tanne2.sno',
    'tanne3.tem', 'tanne3.win', 'tanne3.sno',
    'tanne4.tem', 'tanne4.win', 'tanne4.sno',
    'tanne5.tem', 'tanne5.win', 'tanne5.sno',
    # maple sprites - unknown frame count but safe to use Start:0
    'maple1.tem', 'maple1.win', 'maple1.sno',
    'maple2.tem', 'maple2.win', 'maple2.sno',
    'maple3.tem', 'maple3.win', 'maple3.sno',
    'maple4.tem', 'maple4.win', 'maple4.sno',
}


def fix_resources(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    output = []
    for line in lines:
        stripped = line.rstrip()
        indent = len(stripped) - len(stripped.lstrip('\t'))
        content_part = stripped.lstrip('\t')
        if indent == 2 and content_part.startswith('Filename:'):
            fn = content_part.split(':', 1)[1].strip()
            m = re.match(r'^corrupt(\d+)\.shp$', fn)
            if m:
                output.append(f'\t\tFilename: corrupt{m.group(1)}.tem')
                continue
        output.append(line.rstrip('\n'))
    with open(filepath, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(output))
    print(f'Fixed {os.path.basename(filepath)}')


def fix_decorations(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    output = []
    i = 0
    current_actor = None
    current_seq = None
    in_tileset_block = False
    current_seq_tileset_files = []
    current_seq_is_single_frame = False

    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip()
        indent = len(stripped) - len(stripped.lstrip('\t'))
        content_part = stripped.lstrip('\t')

        # Track actor
        if indent == 0 and content_part and content_part.endswith(':') and not content_part.startswith('#'):
            current_actor = content_part[:-1].strip()
            in_tileset_block = False

        # Track sequence
        if indent == 1 and content_part and content_part.endswith(':') and not content_part.startswith('#'):
            current_seq = content_part[:-1].strip()
            in_tileset_block = False
            current_seq_tileset_files = []
            current_seq_is_single_frame = False

        # Track TilesetFilenames block
        if indent == 2 and content_part.startswith('TilesetFilenames:'):
            in_tileset_block = True
        elif indent == 2 and content_part and not content_part.startswith('#'):
            if not content_part.startswith('TilesetFilenames:'):
                in_tileset_block = False

        # Collect TilesetFilenames entries and check if single-frame
        if indent == 3 and in_tileset_block and ':' in content_part:
            key, val = content_part.split(':', 1)
            val_stripped = val.strip().lower()
            current_seq_tileset_files.append(val_stripped)
            # Fix tc0x.des -> tc0x.tem for DESERT
            if key.strip() == 'DESERT' and val_stripped.endswith('.des'):
                base = val_stripped[:-4]
                # Check if .des doesn't exist (for tc0x group, .des doesn't exist)
                if re.match(r'^tc0[0-9]$', base):
                    output.append(f'\t\t\t{key.strip()}: {base}.tem')
                    i += 1
                    continue

        # After processing TilesetFilenames, check if single-frame
        if current_seq_tileset_files:
            current_seq_is_single_frame = any(
                f in SINGLE_FRAME_TREE_SPRITES for f in current_seq_tileset_files
            )

        # Fix Filename: at indent 2 in decorations.yaml
        if indent == 2 and content_part.startswith('Filename:'):
            fn = content_part.split(':', 1)[1].strip()
            if '#' in fn:
                fn = fn.split('#')[0].strip()

            # tc0x.shp -> TilesetFilenames with tc0x.tem (no .des for DESERT)
            if fn in TC_TILESET_MAP:
                base = TC_TILESET_MAP[fn]
                output.append('\t\tTilesetFilenames:')
                for ts, ext in TILESET_EXTS_SAFE.items():
                    output.append(f'\t\t\t{ts}: {base}{ext}')
                # Reset to single-frame tracking for this sequence
                current_seq_tileset_files = [f'{base}{ext}' for ext in TILESET_EXTS_SAFE.values()]
                current_seq_is_single_frame = False  # tc0x sprites have multiple frames
                i += 1
                continue

            # For husk actors using single-frame sprites: treat as single-frame
            if fn.lower() in SINGLE_FRAME_TREE_SPRITES and current_actor and current_actor.endswith('.husk'):
                current_seq_is_single_frame = True

        # Fix Start: N (N > 0) for single-frame sprite sequences in husk actors
        if indent == 2 and content_part.startswith('Start:') and current_actor and current_actor.endswith('.husk'):
            if current_seq_is_single_frame:
                start_val = content_part.split(':', 1)[1].strip()
                try:
                    if int(start_val) > 0:
                        output.append('\t\tStart: 0')
                        i += 1
                        continue
                except ValueError:
                    pass

        # Fix Length: N (N > 1) for single-frame sprite sequences in husk actors
        if indent == 2 and content_part.startswith('Length:') and current_actor and current_actor.endswith('.husk'):
            if current_seq_is_single_frame:
                length_val = content_part.split(':', 1)[1].strip()
                try:
                    if int(length_val) > 1:
                        output.append('\t\tLength: 1')
                        i += 1
                        continue
                except ValueError:
                    pass

        output.append(line.rstrip('\n'))
        i += 1

    with open(filepath, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(output))
    print(f'Fixed {os.path.basename(filepath)}')


fix_resources(os.path.join(SEQ_DIR, 'resources.yaml'))
fix_decorations(os.path.join(SEQ_DIR, 'decorations.yaml'))
print('Done.')
