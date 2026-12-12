# SPDX-License-Identifier: GPL-2.0-or-later
"""python3 tests/boot-fit/run.py /path/to/u-boot [--adapted | --locate] (native CC, no target build)."""
from pathlib import Path
import os
import re
import subprocess as sp
import sys
import tempfile

pin = 'e50b1e8715011def8aff1588081a2649a2c6cd47'
if len(sys.argv) not in (2, 3) or (len(sys.argv)==3 and sys.argv[2] not in ('--adapted', '--locate')):
    sys.exit(__doc__)
adapted = len(sys.argv)==3
locate = adapted and sys.argv[2]=="--locate"
root = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
lib = root / 'scripts/dtc/libfdt'
sources = {
    'arch/arm/mach-snapdragon/board.c':
        'ddr_bank_cmp qcom_configure_bi_dram qcom_parse_memory board_fdt_blob_setup',
    'arch/arm/mach-snapdragon/of_fixup.c': 'ft_board_setup',
    'boot/image-fit.c':
        'fit_check_format fit_conf_get_node fit_image_get_node fit_conf_get_prop_node_index '
        'fit_image_get_data_offset fit_image_get_data_position fit_image_get_data_size '
        'fit_image_get_emb_data fit_image_get_data',
    'lib/fdtdec.c':
        'fdtdec_get_number fdt_get_resource fdtdec_get_is_enabled fdtdec_get_bool',
    'boot/image-fdt.c': 'boot_fdt_reserve_region boot_fdt_add_mem_rsv_regions',
    'lib/lmb.c': 'lmb_reserve_common',
    'boot/fdt_support.c':
        'fdt_find_or_add_subnode fdt_setprop_uxx fdt_pack_reg fdt_fixup_memory_banks '
        'board_fdt_chosen_bootargs fdt_chosen fdt_initrd',
    'arch/arm/lib/bootm-fdt.c': 'arch_fixup_fdt',
}

allocator = {
    'include/alist.h': 'alist_err alist_full',
    'lib/alist.c': 'alist_init alist_uninit alist_expand_to alist_expand_by',
    'lib/lmb.c': 'lmb_addrs_overlap lmb_addrs_adjacent lmb_regions_check '
                 'lmb_remove_region lmb_coalesce_regions lmb_resize_regions '
                 'lmb_add_region_flags lmb_overlap_checks lmb_map_update_notify '
                 'lmb_reserve lmb_add lmb_add_memory _lmb_alloc_base _lmb_alloc_addr '
                 'lmb_alloc_mem lmb_is_reserved_flags lmb_setup',
}


def git(*args):
    return sp.check_output(['git', '-C', root, *args], text=True).strip()

if git('rev-parse', 'HEAD') != pin or git('status', '--porcelain', '--',
        *sources, *allocator, 'include/lmb.h', 'include/image.h', 'scripts/dtc/libfdt'):
    sys.exit('Need clean pinned U-Boot ' + pin)

def emit(out, groups):
    for path, names in groups.items():
        src = (root / path).read_text()
        for name in names.split():
            match, = re.finditer(r'^[a-zA-Z_][^;\n]*?\b' + name +
                                 r'\([^;]*?\n\{[\s\S]*?\n\}', src, re.M)
            print('#line', src.count('\n', 0, match.start()) + 1,
                  '"' + path + '"', file=out)
            print(match.group(), file=out)


with tempfile.TemporaryDirectory() as work:
    tmp = Path(work)
    with (tmp / 'upstream.h').open('w') as out:
        for line in (root / 'include/image.h').read_text().splitlines():
            if re.match(r'^#define FIT_(IMAGES_PATH|CONFS_PATH|DATA\w*_PROP|DEFAULT_PROP|DESC_PROP|TIMESTAMP_PROP)\s', line):
                print(line, file=out)
        emit(out, sources)
    if adapted:
        with (tmp / 'allocator.h').open('w') as out:
            for path, begin, end in [
                ('include/alist.h', 'struct alist {', ' * alist_has()'),
                ('include/lmb.h', '#define LMB_ALLOC_ANYWHERE', ' * lmb_alloc_mem()'),
            ]:
                src = (root / path).read_text()
                print(src[src.index(begin):src.rindex('/**', 0, src.index(end))], file=out)
            for line in (root / 'lib/lmb.c').read_text().splitlines():
                if line.startswith(('#define LMB_RGN_', 'static struct lmb lmb;')):
                    print(line, file=out)
            emit(out, allocator)
    exe = tmp / 'probe'
    sp.run([os.environ.get('CC', 'cc'), *(['-DADAPTED'] if adapted else []), *(['-DLOCATE'] if locate else []),
            '-std=gnu11', '-O2', '-fno-strict-aliasing',
            *(['-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-no-pie']
              if os.environ.get('SANITIZE') == '1' else []),
            '-Werror=implicit-function-declaration', '-I', tmp, '-I', lib,
            here / 'probe.c', *sorted(lib.glob('*.c')), *(['-lcrypto'] if locate else []), '-o', exe], check=True)
    sp.run([exe], check=True)
