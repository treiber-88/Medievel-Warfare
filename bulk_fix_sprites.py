#!/usr/bin/env python3
"""
Bulk fix missing sprite references in MW sequence files.
Handles: resource sprites (.shp -> .tem), explosion names (add .shp),
tileset sprites (ti/sc/cr), decoration husks.
"""
import os, re

SEQ_DIR = r'C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable\mods\mw\sequences'
MOD_DIR = r'C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable\mods\mw'

# Build asset set from loose files
assets = set()
for root, dirs, files in os.walk(MOD_DIR):
    for f in files:
        assets.add(f.lower())

TILESET_EXTS = {'TEMPERAT': '.tem', 'WINTER': '.win', 'SNOW': '.sno',
                'DESERT': '.des', 'JUNGLE': '.jun', 'INTERIOR': '.tem'}

def sprite_exists(name):
    return name.lower() in assets

# Simple .shp -> .tem substitutions for resources
SHP_TO_TEM = {}
res_bases = ['rescrop', 'rescorn', 'resgrain', 'reswoodall', 'wood',
             'guns3', 'guns4', 'guns5', 'guns6'] + \
            [f'resgol{i}' for i in range(1, 11)] + \
            [f'ironres{i}' for i in range(1, 13)] + \
            [f'reslumb{i}' for i in range(1, 7)] + \
            [f'resgoods{i}' for i in range(1, 6)]
for b in res_bases:
    if sprite_exists(b + '.tem'):
        SHP_TO_TEM[b + '.shp'] = b + '.tem'

# Explosion sprites missing extension
MISSING_EXT = ['chemball', 'napalm1', 'napalm2', 'napalm3',
               'veh-hit3', 'veh-hit2', 'veh-hit1', 'frag1', 'frag3', 'art-exp1']

# burningprints.shp substitute
SHP_TO_TEM['burningprints.shp'] = 'fire4.shp'

# tsbulbtest.shp substitute (use a basic light sprite)
SHP_TO_TEM['tsbulbtest.shp'] = 'firepit.shp'


# tc0x.shp and tc0x.husk fixes
# tc04, tc05, tc03, tc02, tc01 use maple4/2/3/3/1 respectively
TC_PARENT_SPRITE = {
    'tc04': 'maple4', 'tc04.husk': 'maple4',
    'tc05': 'maple2', 'tc05.husk': 'maple2',
    'tc03': 'maple3', 'tc03.husk': 'maple3',
    'tc02': 'maple3', 'tc02.husk': 'maple3',
    'tc01': 'maple1', 'tc01.husk': 'maple1',
}

# t01-t18 husk sprites
# The t01-t18 are tanne/tree sprites. Look up their parent sprites from sequence file.
# For now map to common tree sprites based on what exists
T_PARENT_SPRITE = {}
for i in range(1, 20):
    num = i
    if num <= 4:
        T_PARENT_SPRITE[f't{num:02d}'] = f'tanne{num}.tem'
        T_PARENT_SPRITE[f't{num:02d}.husk'] = f'tanne{num}.tem'
    elif num <= 9:
        T_PARENT_SPRITE[f't{num:02d}'] = f'tree{num-4}.tem'
        T_PARENT_SPRITE[f't{num:02d}.husk'] = f'tree{num-4}.tem'
    else:
        # t10-t18 - use tanne or tree sprites cyclically
        idx = ((num - 5) % 9) + 1
        T_PARENT_SPRITE[f't{num:02d}'] = f'tanne{min(idx, 5)}.tem'
        T_PARENT_SPRITE[f't{num:02d}.husk'] = f'tanne{min(idx, 5)}.tem'

# Special cases from earlier reads
T_PARENT_SPRITE.update({
    't06': 'tanne1.tem', 't06.husk': 'tanne1.tem',
    't06a': 'tanne2.tem', 't06b': 'tanne3.tem',
    't07': 'tree1.tem', 't07.husk': 'tree1.tem',
    't08': 'tree2.tem', 't08.husk': 'tree2.tem',  # t08.des exists
    't10': 'tanne5.tem', 't10.husk': 'tanne5.tem',
    't11': 'tree3.tem', 't11.husk': 'tree3.tem',
    't12': 'tree4.tem', 't12.husk': 'tree4.tem',
    't13': 'tree5.tem', 't13.husk': 'tree5.tem',
    't14': 'tree6.tem', 't14.husk': 'tree6.tem',
    't15': 'tree7.tem', 't15.husk': 'tree7.tem',
    't16': 'tree8.tem', 't16.husk': 'tree8.tem',
    't17': 'tree9.tem', 't17.husk': 'tree9.tem',
    't18': 'destree1.des', 't18.husk': 'destree1.des',  # desert tree
})

# v01-v18 vine/vegitation sprites (use v19.shp as fallback since it exists)
V_SPRITES = {}
for i in range(1, 24):
    if not sprite_exists(f'v{i:02d}.shp') and not sprite_exists(f'v{i:02d}.tem'):
        V_SPRITES[f'v{i:02d}.shp'] = 'v19.shp'
        V_SPRITES[f'v{i:02d}.des'] = 'v19.shp'
        V_SPRITES[f'v{i:02d}.tem'] = 'v19.shp'


def get_tileset_filenames_lines(base, jungle_ext='.tem', interior_ext='.tem'):
    """Generate TilesetFilenames block lines for tileset sprites."""
    lines = ['\t\tTilesetFilenames:']
    for tileset in ['TEMPERAT', 'WINTER', 'SNOW', 'DESERT', 'JUNGLE', 'INTERIOR']:
        if tileset == 'JUNGLE':
            ext = jungle_ext
        elif tileset == 'INTERIOR':
            ext = interior_ext
        else:
            ext = TILESET_EXTS[tileset]
        fn = base + ext
        if not sprite_exists(fn):
            fn = base + '.tem'  # fallback to TEMPERAT
        lines.append(f'\t\t\t{tileset}: {fn}')
    return lines


def fix_tc_husk_filename(actor_name, filename_val):
    """Fix tc0x.husk and tc0x.shp filenames."""
    # Check if it's a dotted actor name without extension
    if '.' not in filename_val and actor_name:
        parent = TC_PARENT_SPRITE.get(actor_name)
        if parent:
            return parent + '.tem'
    # Check tc0x.husk format
    if filename_val in TC_PARENT_SPRITE:
        return TC_PARENT_SPRITE[filename_val] + '.tem'
    return None


def process_file(filepath):
    fname = os.path.basename(filepath)
    with open(filepath, 'r', encoding='utf-8-sig', newline='') as f:
        content = f.read()

    lines = content.splitlines()
    output = []
    i = 0
    current_actor = None
    in_tileset_filenames = False

    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip()
        indent = len(stripped) - len(stripped.lstrip('\t'))
        content_part = stripped.lstrip('\t')

        # Track actor
        if indent == 0 and content_part and content_part.endswith(':') and not content_part.startswith('#'):
            current_actor = content_part[:-1].strip()
            in_tileset_filenames = False

        # Track TilesetFilenames block
        if indent == 2:
            if content_part.startswith('TilesetFilenames:'):
                in_tileset_filenames = True
            elif content_part and not content_part.startswith('#'):
                in_tileset_filenames = False
        if indent < 2:
            in_tileset_filenames = False

        # Fix Filename: at indent 2
        if indent == 2 and content_part.startswith('Filename:'):
            fn = content_part.split(':', 1)[1].strip()
            if '#' in fn:
                fn = fn.split('#')[0].strip()

            new_fn = None

            # 1. Fix missing extension for explosion sprites
            if fn in MISSING_EXT:
                new_fn = fn + '.shp'

            # 2. Fix .shp -> .tem for resource/custom sprites
            elif fn.lower() in {k.lower(): k for k in SHP_TO_TEM}:
                new_fn = SHP_TO_TEM[fn.lower() if fn.lower() in SHP_TO_TEM else fn]

            # 3. Fix tc/t husk filenames (no extension)
            elif '.' not in fn and fn:
                # Might be a bare filename (no extension)
                tc_fix = fix_tc_husk_filename(current_actor, fn)
                if tc_fix:
                    new_fn = tc_fix
                elif fn in T_PARENT_SPRITE:
                    new_fn = T_PARENT_SPRITE[fn]
                # If we can't figure it out, add .shp as last resort
                # (but only if it doesn't exist as-is)
                elif not sprite_exists(fn + '.shp') and not sprite_exists(fn + '.tem'):
                    pass  # leave as-is, might crash
                elif sprite_exists(fn + '.shp'):
                    new_fn = fn + '.shp'
                elif sprite_exists(fn + '.tem'):
                    new_fn = fn + '.tem'

            # 4. Fix tc0x.husk type (file has .husk extension which doesn't exist)
            elif fn.endswith('.husk'):
                base = fn[:-5]  # strip .husk
                parent = TC_PARENT_SPRITE.get(fn, TC_PARENT_SPRITE.get(base))
                if parent:
                    new_fn = parent + '.tem'
                elif sprite_exists(base + '.tem'):
                    new_fn = base + '.tem'

            # 5. Fix v0x.shp/des that don't exist
            elif fn.lower() in {k.lower(): v for k, v in V_SPRITES.items()}:
                new_fn = V_SPRITES.get(fn, V_SPRITES.get(fn.lower()))

            if new_fn and new_fn != fn:
                orig_comment = ''
                orig_fn_part = content_part.split(':', 1)[1]
                if '#' in orig_fn_part:
                    orig_comment = ' ' + orig_fn_part[orig_fn_part.index('#'):]
                output.append(f'\t\tFilename: {new_fn}')
                i += 1
                continue

        # Fix TilesetFilenames entries at indent 3 (v01.shp -> v19.shp etc.)
        if indent == 3 and in_tileset_filenames and ':' in content_part:
            key, val = content_part.split(':', 1)
            val = val.strip()
            new_val = None
            if val.lower() in {k.lower(): v for k, v in V_SPRITES.items()}:
                new_val = 'v19.shp'
            elif val.lower() in {k.lower(): v for k, v in SHP_TO_TEM.items()}:
                new_val = SHP_TO_TEM[val.lower() if val.lower() in SHP_TO_TEM else val]
            if new_val:
                output.append(f'\t\t\t{key.strip()}: {new_val}')
                i += 1
                continue

        output.append(line)
        i += 1

    new_content = '\n'.join(output)
    if content.endswith('\n'):
        new_content += '\n'

    with open(filepath, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new_content)


def fix_ti_sc_cr(filepath):
    """Fix ti1-12.shp, sc1-6.shp, cr1-6.shp to TilesetFilenames blocks."""
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    output = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip()
        indent = len(stripped) - len(stripped.lstrip('\t'))
        content_part = stripped.lstrip('\t')

        if indent == 2 and content_part.startswith('Filename:'):
            fn = content_part.split(':', 1)[1].strip()
            m = re.match(r'^(ti\d+|sc\d+|cr\d+|corrupt\d+)\.shp$', fn, re.IGNORECASE)
            if m:
                base = m.group(1).lower()
                # These sprites are in TD mix files, so sprite_exists() won't find them.
                # ti/sc/cr use .tem/.des/.win/.sno; corrupt uses .shp (in conquer.mix)
                is_corrupt = base.startswith('corrupt')
                if not is_corrupt:
                    output.append('\t\tTilesetFilenames:')
                    for tileset in ['TEMPERAT', 'WINTER', 'SNOW', 'DESERT', 'JUNGLE', 'INTERIOR']:
                        ext = TILESET_EXTS[tileset]
                        output.append(f'\t\t\t{tileset}: {base}{ext}')
                    i += 1
                    continue
                # corrupt sprites: keep as corrupt1.shp (exists in mix)

        output.append(line.rstrip('\n'))
        i += 1

    new_content = '\n'.join(output)
    with open(filepath, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new_content)


def main():
    files = sorted(f for f in os.listdir(SEQ_DIR) if f.endswith('.yaml'))
    for fname in files:
        fpath = os.path.join(SEQ_DIR, fname)
        print(f'Fixing {fname}...')
        try:
            process_file(fpath)
            if fname in ('misc.yaml', 'misc2.yaml', 'interior.yaml'):
                fix_ti_sc_cr(fpath)
        except Exception as e:
            print(f'  ERROR in {fname}: {e}')
            import traceback; traceback.print_exc()
    print('Done.')


if __name__ == '__main__':
    main()
