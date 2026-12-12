#!/usr/bin/env python3
"""Round 4 offline-only packer for the exact accepted USB2 producer + Userspace ZIPs."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
AOSP_COMMIT = '7209a7164f1772db43f92928012c86a00f6202ff'
KERNEL = '8358090d0078139dcb5ac47d66a441232abd3822'
RELEASE = '7.3.0-rc6-oneli-usb2diag1-g8358090d0078'
VERMAGIC = RELEASE + ' SMP preempt mod_unload aarch64'
PRODUCER_WORKFLOW = 'c21cb59e17a0fc32184101455663ccafd04745fc'
USERSPACE = 'fc3fb708d8901fab7635feab738ef40497d75695'
PRODUCER_ZIP = 'b7e9e2ceb7f9ab827d8a3781302cd37294cf38c6043246f0a2bd29fd4526f7a1'
USERSPACE_ZIP = 'b8f35c4fea09f1cd056cc46941ab49ec13a875341a64271a0f69cfab3a42489d'
IMAGE = 'd610e33560193d9f9bd98cda8a500e683fcb72ec95680d7ff61ff9324050f297'
CONFIG = 'f7b1895f306b55a92c65449120ec9dbcd561b54a0667d68a1e2cdbcdded8ccfc'
DTB = 'a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2'
MODULES = 'e1ed2be277cae0152eb3ccf0b1d807884622ad65479920ffa54aace7967c8a24'
MODULE_MANIFEST = '4e3e1522931c210aff65ad74b3292841b7c09ac1dbeb9176cd329dab67d18ec8'
CPIO = 'd16b91acf53748e77820b156cdefcc163dde97a7debdcf1aa03a01f9c26b14fa'
GZIP = 'b136087b060702f527f7a2af946acd3684a82f078e8b1aaf150b85ea017ec1ff'
META = '962db37b7b402dacd444d3ea4200daab0630f01c7b0b119870808a1086a892ce'
INIT = '8e3c187db4e5977d734aecc0424297703858636fedeafade4062864285e21837'
BUSYBOX = '7d93682be37cf6ed46699f6fff546b80bf133cf8ec342c2d04bc23387f78bc34'
BUSYBOX_DEB = 'c833be48abfa16bc19c4966ec93e289ff1ce5d2f1476cad3a57bd105378cd15c'
PCI = 'kernel/drivers/pci/pwrctrl/pci-pwrctrl-pwrseq.ko'
ACM = ['kernel/drivers/usb/gadget/libcomposite.ko',
       'kernel/drivers/usb/gadget/function/u_serial.ko',
       'kernel/drivers/usb/gadget/function/usb_f_acm.ko']
PREFIX = 'lib/modules/' + RELEASE + '/'
MODHASH = dict(zip([PREFIX + x for x in [PCI] + ACM], [
    '8514e578d9ddfa4bd95bf42c29371deaff78e6a2ace6157bd74cb34ee57b7374',
    'c1b76f6c8858e6144f30c2cf1c585f642ff532c343335c0d9c54eebae4b0bc90',
    'abf99457b9991e682afd1baabdbd01f63cd66c6088f348bc4d8249bbcd2ab8e8',
    '05e53d114564b5489e13016993bd2a748f15f69d251b0c979e3227199ab583c4']))
BASE_CMD = 'console=ttyMSM0,115200n8 loglevel=8 printk.time=1 rdinit=/init'
WARNING = ('pid.codes 1209:0001 is non-unique, private testing only. Never use outside testing '
           'or for redistribution, sale or manufacture. No USB-IF approval or exclusive allocation claimed.')
# The permitted pair is a validation rule, NEVER a default or a public image identity.
PRIVATE_PAIR = ('0x1209', '0x0001')  # See WARNING above.
LEGACY_BLOBS = {
    'scripts/package_oneli_native_v2_ram_diag.py': 'cdb1676bfd6da3d2ff5b6dc238ea0602499ece1c',
    'scripts/package_oneli_reduced_native_diag.py': '0c9355158796c79ee036d32d4757aa9798e54e8c',
    'scripts/build_oneli_native_host_candidate.py': '8221b23255489f7e94d3b267106c36db02c31df5',
    'scripts/oneli_boot_v4_layout.py': 'cd271098bf9290372323dcd068b53d19de041f6e',
    'configs/oneli-native-host-header-inputs-v1.json': '546d21b4c717780dea72260870da5a51bb84b1d8'}
AOSP_BLOBS = {
    'mkbootimg.py': 'ec2958179691a434df917cd1b6f196edaa80e31d',
    'unpack_bootimg.py': 'a3f1a508796b5af54216397b05637f1f5e692a3d',
    'gki/generate_gki_certificate.py': '2797cca446f6aecef1c061cfb5696ba74fddd779'}


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, digest, size=None):
    data = path.read_bytes()
    need((size is None or len(data) == size) and sha(data) == digest, 'input identity mismatch: ' + str(path))
    return data


def verify_blobs(root, table):
    for name, expected in table.items():
        data = (root / name).read_bytes()
        git_blob = hashlib.sha1(('blob %d\0' % len(data)).encode() + data).hexdigest()
        need(git_blob == expected, 'tool blob differs: ' + name)


def command(private, vid=None, pid=None, ack=False):
    if not private:
        need(vid is None and pid is None and not ack, 'generic mode must contain no identity')
        return BASE_CMD
    need(not os.environ.get('GITHUB_ACTIONS') and not os.environ.get('CI'), 'private packaging forbidden in CI')
    need(ack and (vid, pid) == PRIVATE_PAIR, WARNING + ' Explicit authorized IDs and acknowledgement required.')
    return BASE_CMD + ' razr.usb_diag=1 razr.usb_vid=' + vid + ' razr.usb_pid=' + pid


def files_from_zip(path, digest, size, wanted, destination):
    read(path, digest, size)  # Verify the original ZIP bytes before opening.
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        need(len(names) == len(set(names)), 'duplicate ZIP entry')
        need(z.testzip() is None, 'ZIP CRC failure')
        for n in wanted:
            need(n in names, 'missing ZIP input ' + n)
            info = z.getinfo(n)
            need(not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16), 'nonregular ZIP input')
            out = destination / n
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(z.read(n))


def manifest(path, prefix='', count=None):
    rows = path.read_text().splitlines()
    result = {}
    for row in rows:
        m = re.fullmatch(r'([a-f0-9]{64})  ' + re.escape(prefix) + r'([A-Za-z0-9_.+/-]+)', row)
        need(m is not None, 'invalid manifest row: ' + row)
        name = m[2]
        p = PurePosixPath(name)
        need(not p.is_absolute() and '..' not in p.parts and name not in result, 'invalid/duplicate manifest path')
        result[name] = m[1]
    need(count is None or len(result) == count, 'manifest count mismatch')
    return result


def arm64_elf(data):
    return data[:6] == b'\x7fELF\x02\x01' and len(data) >= 64 and struct.unpack_from('<H', data, 18)[0] == 183


def module_magic(data):
    # Read the actual ELF64 .modinfo section, not arbitrary matching bytes.
    need(arm64_elf(data) and struct.unpack_from('<H', data, 16)[0] == 1, 'not AArch64 ET_REL module')
    off = struct.unpack_from('<Q', data, 40)[0]
    entsize, count, string_index = struct.unpack_from('<HHH', data, 58)
    need(entsize == 64 and 0 < string_index < count and off + entsize * count <= len(data), 'ELF section table')
    def section(i):
        pos = off + i * entsize
        name = struct.unpack_from('<I', data, pos)[0]
        start, size = struct.unpack_from('<QQ', data, pos + 24)
        return name, start, size
    _, start, size = section(string_index)
    need(start + size <= len(data), 'ELF section name table')
    strings = data[start:start+size]
    found = []
    for i in range(count):
        name, start, size = section(i)
        need(name < len(strings), 'ELF section name offset')
        if strings[name:].split(b'\0', 1)[0] == b'.modinfo':
            need(start + size <= len(data), 'ELF modinfo bounds')
            found.extend(s[9:].decode('ascii') for s in data[start:start+size].split(b'\0') if s.startswith(b'vermagic='))
    need(found == [VERMAGIC], 'module vermagic mismatch')
    return found[0]


def verify_modules(release, members):
    read(release/'module-sha256.txt', MODULE_MANIFEST)
    hashes = manifest(release/'module-sha256.txt', count=1175)
    need(all(p.startswith(PREFIX) and p.endswith('.ko') for p in hashes), 'mixed module release')
    need({p: hashes.get(p) for p in MODHASH} == MODHASH, 'embedded module manifest mismatch')
    found, deps = set(), None
    proc = subprocess.Popen(['zstd', '-dc', str(release/'radio-modules.tar.zst')], stdout=subprocess.PIPE)
    try:
        with tarfile.open(fileobj=proc.stdout, mode='r|') as t:
            for item in t:
                n = item.name.rstrip('/')
                if n.endswith('.ko'):
                    need(item.isfile() and n in hashes and n not in found, 'unexpected module ' + n)
                    data = t.extractfile(item).read()
                    need(sha(data) == hashes[n], 'module hash mismatch ' + n)
                    module_magic(data)
                    if n in MODHASH:
                        need(data == members[n]['bytes'], 'embedded module differs ' + n)
                    found.add(n)
                elif n == PREFIX + 'modules.dep':
                    need(item.isfile() and deps is None, 'duplicate/missing modules.dep')
                    deps = {}
                    for row in t.extractfile(item).read().decode().splitlines():
                        name, sep, children = row.partition(':')
                        need(sep and name not in deps, 'invalid module dependency row')
                        deps[name] = children.split()
        proc.stdout.close()
        need(proc.wait() == 0, 'zstd decompression failed')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    need(found == set(hashes) and deps is not None, 'module inventory differs')
    need(set(deps) == {n[len(PREFIX):] for n in found}, 'modules.dep inventory differs')
    need(all(c in deps for children in deps.values() for c in children), 'unresolved module dependency')
    need(deps[PCI] == [], 'PCI early module changed')
    order = []
    def visit(name, stack=()):
        need(name in deps and name not in stack, 'cyclic/missing dependency')
        if name not in order:
            for dep in deps[name]:
                visit(dep, (*stack, name))
            order.append(name)
    for name in ACM:
        visit(name)
    need(order == ACM, 'ACM dependency closure differs')
    return len(found)


def validate_qemu(user):
    for mode in ('shutdown', 'hold', 'no-controller'):
        log = (user/'evidence'/f'{mode}.log').read_text()
        args = json.loads((user/'evidence'/f'{mode}.command.json').read_text())
        need(args[args.index('-kernel')+1] == 'work/release/Image' and args[args.index('-initrd')+1] == 'candidate/radio-usb-acm.cpio.gz', 'QEMU input paths')
        need((user/'evidence'/f'{mode}.exit').read_text().strip() == '0', 'QEMU exit')
        for token in ('RADIO_EARLY_PID1=1', 'RADIO_EARLY_RELEASE='+RELEASE, 'RADIO_EARLY_INSMOD_OK='+PCI, 'RADIO_EARLY_READY_V1'):
            need(token in log, 'QEMU missing ' + token)
        if mode == 'shutdown':
            need('RADIO_EARLY_QEMU_SHUTDOWN' in log and 'Power down' in log, 'QEMU shutdown')
        else:
            need('RADIO_EARLY_HOLD' in log and 'Power down' not in log and 'RAZR_USB_ACM_READY_V1' not in log, 'QEMU hold')
            if mode == 'hold':
                need('RAZR_USB_ACM_' not in log, 'disabled-mode USB marker')
            else:
                for token in ('KMSG_DEVICE_PRESENT', 'UDC_ABSENT', 'RESIDENT_HOLD_FALLBACK'):
                    need('RAZR_USB_ACM_'+token in log, 'QEMU missing '+token)
                need('RAZR_USB_ACM_BOUND=' not in log, 'unexpected no-controller binding')
    need(all(x+'_PASS' in (user/'evidence/qemu.log').read_text() for x in ('QEMU_SHUTDOWN','QEMU_HOLD','QEMU_NO_CONTROLLER')), 'QEMU summary')


def validate_inputs(args, work, legacy):
    release_names = ('Image','Module.symvers','System.map','kernel.config','kernel.release','module-sha256.txt',
                     'modules.order','radio-modules.tar.zst','sm8475-motorola-oneli.dtb','source-identity.txt','SHA256SUMS')
    files_from_zip(args.producer, PRODUCER_ZIP, 44661310, ['release/'+n for n in release_names], work/'producer')
    users = ['radio-usb-acm.cpio','radio-usb-acm.cpio.gz','usb-acm-inputs.json','SHA256SUMS','evidence/qemu.log','evidence/host-fixtures.log']
    users += ['evidence/'+mode+suffix for mode in ('shutdown','hold','no-controller') for suffix in ('.log','.exit','.command.json')]
    user = work/'userspace'
    files_from_zip(args.userspace, USERSPACE_ZIP, 2169467, users, user)
    release = work/'producer/release'
    need(legacy.accepted.check_release_manifest(release) == 10, 'producer release manifest')
    need(set(manifest(release/'SHA256SUMS', './', 10)) == set(release_names)-{'SHA256SUMS'}, 'producer manifest coverage')
    for n,h in manifest(user/'SHA256SUMS',count=3).items():
        read(user/n,h)
    need(set(manifest(user/'SHA256SUMS')) == set(users[:3]), 'Userspace manifest coverage')
    image = read(release/'Image', IMAGE, 36502016)
    cfg = read(release/'kernel.config', CONFIG)
    dtb = read(release/'sm8475-motorola-oneli.dtb', DTB)
    read(release/'radio-modules.tar.zst', MODULES)
    need((release/'kernel.release').read_text().strip() == RELEASE, 'release mismatch')
    identity = dict(l.split('=',1) for l in (release/'source-identity.txt').read_text().splitlines())
    need(identity.get('kernel_source') == KERNEL and identity.get('project_workflow') == PRODUCER_WORKFLOW and identity.get('kernel_release') == RELEASE, 'producer identity mismatch')
    for symbol in ('ARM64','BLK_DEV_INITRD','RD_GZIP','SERIAL_QCOM_GENI','SERIAL_QCOM_GENI_CONSOLE','MODULES','USB_GADGET','USB_DWC3_DUAL_ROLE','I2C_QCOM_GENI','QCOM_GPI_DMA','PHY_NXP_PTN3222','PHY_SNPS_EUSB2','USB_CONFIGFS_ACM'):
        need('CONFIG_'+symbol+'=y' in cfg.decode().splitlines(), 'missing built-in '+symbol)
    for symbol in ('PCI_PWRCTRL_PWRSEQ','USB_CONFIGFS','USB_LIBCOMPOSITE','USB_U_SERIAL','USB_F_ACM'):
        need('CONFIG_'+symbol+'=m' in cfg.decode().splitlines(), 'missing module '+symbol)
    need(image[56:60] == b'ARM\x64' and struct.unpack_from('<QQQ',image,8) == (0,37224448,10), 'ARM64 Image header')
    need(dtb[:4] == bytes.fromhex('d00dfeed') and int.from_bytes(dtb[4:8],'big') == len(dtb) < 2*1024*1024, 'DTB geometry')
    raw = read(user/'radio-usb-acm.cpio', CPIO, 2127856)
    gz = read(user/'radio-usb-acm.cpio.gz', GZIP, 1060041)
    need(gz[:8] == b'\x1f\x8b\x08\x00\x00\x00\x00\x00' and gzip.decompress(gz) == raw, 'newc gzip mismatch')
    meta = json.loads(read(user/'usb-acm-inputs.json', META, 3041))
    expected = dict(kernel_commit=KERNEL,kernel_release=RELEASE,producer_run=48963434302,producer_artifact=16613391660,
                    producer_workflow=PRODUCER_WORKFLOW,producer_zip_sha256=PRODUCER_ZIP,producer_zip_bytes=44661310,
                    tested_userspace_sha=USERSPACE,image_sha256=IMAGE,config_sha256=CONFIG,dtb_sha256=DTB,
                    modules_archive_sha256=MODULES,module_manifest_sha256=MODULE_MANIFEST,busybox_sha256=BUSYBOX,
                    busybox_package_sha256=BUSYBOX_DEB,init_sha256=INIT,cpio_sha256=CPIO,gzip_sha256=GZIP,
                    cpio_bytes=len(raw),gzip_bytes=len(gz),verified_module_count=1175,vermagic=VERMAGIC,
                    module_order=ACM,early_module_order=[PCI],early_deps={PCI:[]},embedded_module_sha256=MODHASH,
                    shell_enabled=False,hardware_tested=False,usb_identity='explicit private packaging only; no default',
                    descriptor_contract=dict(MaxPower_mA=2,bDeviceClass='0xef',bDeviceProtocol='0x01',
                    bDeviceSubClass='0x02',bmAttributes='0x80',max_speed='high-speed',physical_power_verified=False))
    need(all(meta.get(k) == v for k,v in expected.items()), 'Userspace metadata contract differs')
    members = legacy.accepted.base.newc_parse(raw)
    need(len(members) == 29 and {p for p in members if p.endswith('.ko')} == set(MODHASH), 'newc member inventory')
    need(sha(members['init']['bytes']) == INIT and members['init']['mode'] & 0o111, 'init identity/mode')
    bb = members['bin/busybox']['bytes']
    need(sha(bb) == BUSYBOX and arm64_elf(bb), 'BusyBox bytes/ABI')
    need(members['bin/oneli-usb-acm']['mode'] & 0o111, 'ACM helper not executable')
    need(members['etc/oneli-acm.release']['bytes'].decode().strip() == RELEASE and members['etc/oneli-acm.modules']['bytes'].decode().splitlines() == ACM, 'embedded release/load order')
    for p,h in MODHASH.items():
        need(sha(members[p]['bytes']) == h, 'embedded module digest')
        module_magic(members[p]['bytes'])
    count = verify_modules(release,members)
    validate_qemu(user)
    return release,user,image,gz,dtb,meta,count,len(members)


def pack(aosp, legacy, header, cmdline, image_path, gz_path, dtb_path, out, work):
    cmd = [sys.executable,str(aosp/'mkbootimg.py'),'--header_version','2','--pagesize','4096','--base','0',
           '--kernel_offset',hex(header['kernel_addr']),'--ramdisk_offset',hex(header['ramdisk_addr']),
           '--tags_offset',hex(header['tags_addr']),'--dtb_offset',hex(header['dtb_addr']),
           '--board','oneli','--kernel',str(image_path),'--ramdisk',str(gz_path),'--dtb',str(dtb_path),
           '--cmdline',cmdline,'--output',str(out)]
    subprocess.run(cmd,check=True)
    data = out.read_bytes()
    # Reuse the pinned independent parser unchanged; supply the selected command
    # line in this process only. No legacy accepted input hashes are relaxed.
    old = legacy.CMDLINE
    try:
        legacy.CMDLINE = cmdline
        legacy.check_recipe(header)
        parsed = legacy.parse_v2(data,image_path.read_bytes(),gz_path.read_bytes(),dtb_path.read_bytes(),header)
    finally:
        legacy.CMDLINE = old
    folder = work/'aosp-unpack'
    info = subprocess.check_output([sys.executable,str(aosp/'unpack_bootimg.py'),'--boot_img',str(out),'--out',str(folder)],text=True)
    need('boot image header version: 2' in info,'AOSP unpack header')
    need({p.name for p in folder.iterdir()} == {'kernel','ramdisk','dtb'}, 'unexpected AOSP optional region')
    for n,p in [('kernel',image_path),('ramdisk',gz_path),('dtb',dtb_path)]:
        need((folder/n).read_bytes() == p.read_bytes(), 'AOSP unpack payload mismatch '+n)
    folder2 = work/'aosp-args'
    argv = subprocess.check_output([sys.executable,str(aosp/'unpack_bootimg.py'),'--boot_img',str(out),'--out',str(folder2),'--format','mkbootimg','-0'])
    args = argv.decode().rstrip('\0').split('\0')
    need({p.name for p in folder2.iterdir()} == {'kernel','ramdisk','dtb'},'AOSP reconstruction optional region')
    for n,p in [('kernel',image_path),('ramdisk',gz_path),('dtb',dtb_path)]:
        need((folder2/n).read_bytes() == p.read_bytes(), 'AOSP reconstruction payload mismatch '+n)
    repacked = work/'repack.img'
    subprocess.run([sys.executable,str(aosp/'mkbootimg.py'),*args,'--output',str(repacked)],check=True)
    need(repacked.read_bytes() == data,'AOSP byte-identical repack failed')
    return parsed,info


def fixtures(aosp, legacy, header):
    need(command(False) == BASE_CMD,'generic command')
    for bad in [(False,'0x1111','0x2222',False),(True,None,None,False),(True,'0x1111','0x2222',True)]:
        try:
            command(*bad)
        except ValueError:
            pass
        else:
            raise ValueError('unsafe identity accepted')
    with tempfile.TemporaryDirectory() as td:
        w=Path(td)
        k,g,d = w/'Image',w/'ramdisk',w/'dtb'
        k.write_bytes(b'K'*123); g.write_bytes(b'R'*67); d.write_bytes(bytes.fromhex('d00dfeed00000008'))
        out=w/'fixture.img'
        pack(aosp,legacy,header,BASE_CMD,k,g,d,out,w)
        blob=out.read_bytes()
        for pos in (64,576,1660,4096,4096+123):
            bad=bytearray(blob); bad[pos]^=1
            try:
                legacy.parse_v2(bytes(bad),k.read_bytes(),g.read_bytes(),d.read_bytes(),header)
            except ValueError:
                pass
            else:
                raise ValueError('corrupt v2 fixture accepted at '+str(pos))
    print('USB2_V2_HOST_FIXTURES_PASS')


def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=WARNING)
    p.add_argument('--producer',type=Path)
    p.add_argument('--userspace',type=Path)
    p.add_argument('--aosp',type=Path,required=True)
    p.add_argument('--output',type=Path)
    p.add_argument('--private',action='store_true')
    p.add_argument('--vid');p.add_argument('--pid')
    p.add_argument('--ack-private-bench',action='store_true')
    p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    verify_blobs(ROOT,LEGACY_BLOBS)
    verify_blobs(a.aosp,AOSP_BLOBS)
    import package_oneli_native_v2_ram_diag as legacy
    header=json.loads((ROOT/'configs/oneli-native-host-header-inputs-v1.json').read_text())
    legacy.check_recipe(header)
    if a.self_test:
        need(not a.private and a.vid is None and a.pid is None and not a.ack_private_bench,'fixture cannot package private identity')
        fixtures(a.aosp,legacy,header)
        return
    cmdline=command(a.private,a.vid,a.pid,a.ack_private_bench)
    need(a.producer and a.userspace and a.output and not a.output.exists(),'explicit ZIP inputs and new output directory required')
    a.aosp=a.aosp.resolve()
    with tempfile.TemporaryDirectory() as td:
        work=Path(td)
        release,user,image,gz,dtb,meta,count,members=validate_inputs(a,work,legacy)
        candidate=work/('oneli-usb2diag1.PRIVATE.RAM-TRIAL.UNSIGNED.img' if a.private else 'oneli-usb2diag1.GENERIC-USB-DISABLED.UNSIGNED.img')
        parsed,info=pack(a.aosp,legacy,header,cmdline,release/'Image',user/'radio-usb-acm.cpio.gz',release/'sm8475-motorola-oneli.dtb',candidate,work)
        a.output.mkdir(parents=True,mode=0o700 if a.private else 0o755)
        final=a.output/candidate.name
        shutil.copyfile(candidate,final)
        report=dict(schema='oneli-reduced-radio-v2-ram-trial-offline-v1',
                    status='OFFLINE_STRUCTURAL_PASS_NOT_DEVICE_TESTED_NOT_FLASH_APPROVED',
                    kernel_source_commit=KERNEL,kernel_release=RELEASE,producer_run_id=48963434302,
                    producer_artifact_id=16613391660,producer_zip_sha256=PRODUCER_ZIP,producer_workflow=PRODUCER_WORKFLOW,
                    userspace_run_id=48969089937,userspace_artifact_id=16613834667,userspace_zip_sha256=USERSPACE_ZIP,
                    tested_userspace_sha=USERSPACE,userspace_metadata_sha256=META,
                    image_sha256=IMAGE,kernel_config_sha256=CONFIG,dtb_sha256=DTB,modules_archive_sha256=MODULES,
                    early_gzip_sha256=GZIP,early_cpio_sha256=CPIO,init_sha256=INIT,busybox_sha256=BUSYBOX,
                    module_manifest_sha256=MODULE_MANIFEST,verified_module_count=count,embedded_module_sha256=MODHASH,
                    early_newc_member_count_checked=members,vermagic=VERMAGIC,acm_order=ACM,early_pci=PCI,
                    aosp_mkbootimg_commit=AOSP_COMMIT,candidate_filename=final.name,candidate_sha256=sha(final.read_bytes()),
                    v2_header=parsed,image_runtime_header=dict(file_bytes=len(image),image_size_bytes=37224448,
                    text_offset_bytes=0,flags_hex='0xa',required_alignment_bytes=2097152,actual_load_address_known=False),
                    v2_format_independent_parser='PASS',v2_aosp_independent_unpack='PASS',
                    v2_aosp_repack='PASS_BYTE_IDENTICAL',qemu_prior_exact_inputs='PASS_SHUTDOWN_HOLD_NO_CONTROLLER',
                    usb_diag_enabled=a.private,private_bench_only=a.private,identity_policy=WARNING if a.private else 'no VID/PID supplied; USB diagnostic disabled',
                    descriptor_contract=meta['descriptor_contract'],shell_enabled=False,avb_signature_present=False,
                    native_ram_only_fastboot_supported='UNPROVEN',motorola_downloaded_buffer_selected='UNPROVEN',
                    motorola_dtb_selected='UNPROVEN',vendor_boot_modified=False,other_partitions_modified=False,
                    device_commands_executed=False,hardware_boot_tested=False,flash_approved=False)
        (a.output/'offline-v2-validation.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        (a.output/'aosp-unpack-info.txt').write_text(info)
        paths=sorted(a.output.iterdir())
        (a.output/'SHA256SUMS').write_text(''.join(sha(x.read_bytes())+'  '+x.name+'\n' for x in paths))
        print('USB2_V2_OFFLINE_PASS',final.name,final.stat().st_size,report['candidate_sha256'])


if __name__ == '__main__':
    main()
