"""Synthetic-only regression of the existing v4 native replacement method.
No real kernel, private input, bootable executable or persistent image output.
Run with reviewed scripts on PYTHONPATH and pinned AOSP directory as argv[1].
"""
import argparse, ctypes as C, hashlib, json, struct, sys, tempfile
from pathlib import Path
from unittest.mock import patch
import package_oneli_native_r43 as r
v, rd = r.v, r.v.rd
P = 4096
AOSP = Path(sys.argv[1]).resolve()
RELEASE = 'SYNTHETIC-NOT-A-KERNEL'

def sha(b): return hashlib.sha256(b).hexdigest()
def pad(b, n=P): return b + bytes(-len(b)%n)
def elf(length, marker):
    # Structural ELF only: zero instructions, no valid executable code.
    h=struct.pack('<16sHHIQQQI6H',b'\x7fELF\x02\x01\x01',2,183,1,0x10078,64,0,0,64,56,1,0,0,0)
    return (h+struct.pack('<II6Q',1,5,0,65536,0,length,length,4096)+bytes(4)+marker).ljust(length,b'\0')
def ent(name, data=b'', mode=0o100644, ino=1):
    name=name.encode()+b'\0'; fields=(ino,mode,0,0,1,0,len(data),0,0,0,0,len(name),0)
    return pad(b'070701'+b''.join(b'%08X'%x for x in fields)+name,4)+pad(data,4)
def boot(k,ram,sig=b''):
    h=bytearray(P); struct.pack_into('<8sIIII16xI',h,0,b'ANDROID!',len(k),len(ram),123,1584,4)
    cmd=b'fixture=1 rdinit=/init'; h[44:44+len(cmd)]=cmd; struct.pack_into('<I',h,1580,len(sig))
    return bytes(h)+pad(k)+pad(ram)+pad(sig)
def vendor():
    ram=rd.compress(ent('lib',mode=0o40755)+ent('TRAILER!!!',mode=0))
    dt=b'\xd0\x0d\xfe\xed'+(40).to_bytes(4,'big')+bytes(32)
    table=struct.pack('<III32s16I',len(ram),0,1,b'fixture',*([0]*16)); cfg=b'fixture=1\n'
    h=bytearray(P); h[:8]=b'VNDRBOOT'; struct.pack_into('<II',h,8,4,P); struct.pack_into('<I',h,24,len(ram)); struct.pack_into('<II',h,2096,2128,len(dt)); struct.pack_into('<IIII',h,2112,108,1,108,len(cfg))
    return bytes(h)+pad(ram)+pad(dt)+pad(table)+pad(cfg)
def records(raw):
    # Independent record-boundary reader: no project parse/replace calls.
    out=[]; p=0
    while True:
        assert raw[p:p+6]==b'070701'; size=int(raw[p+54:p+62],16); ns=int(raw[p+94:p+102],16)
        nend=p+110+ns; body=(nend+3)&~3; end=(body+size+3)&~3
        assert raw[nend-1]==0 and end<=len(raw) and not any(raw[nend:body]) and not any(raw[body+size:end])
        name=raw[p+110:nend-1].decode(); out.append((name,raw[p:body],raw[body:body+size],raw[p:end]))
        p=end
        if name=='TRAILER!!!':
            assert not any(raw[p:]); return out

def archive_read(ram):
    # Independent libarchive LZ4/newc reader, complete member payloads in memory.
    l=C.CDLL('libarchive.so.13'); ptr=C.c_void_p
    for name,args,res in [('archive_read_new',[],ptr),('archive_read_support_filter_lz4',[ptr],C.c_int),('archive_read_support_format_cpio',[ptr],C.c_int),('archive_read_open_memory',[ptr,ptr,C.c_size_t],C.c_int),('archive_read_next_header',[ptr,C.POINTER(ptr)],C.c_int),('archive_entry_pathname',[ptr],C.c_char_p),('archive_read_data',[ptr,ptr,C.c_size_t],C.c_ssize_t),('archive_read_free',[ptr],C.c_int)]:
        f=getattr(l,name); f.argtypes=args; f.restype=res
    a=l.archive_read_new(); buf=C.create_string_buffer(ram); data=C.create_string_buffer(65536); rows=[]
    try:
        assert l.archive_read_support_filter_lz4(a)==0 and l.archive_read_support_format_cpio(a)==0 and l.archive_read_open_memory(a,buf,len(ram))==0
        while True:
            e=ptr(); code=l.archive_read_next_header(a,C.byref(e))
            if code==1: return rows
            assert code==0; chunks=[]
            while True:
                n=l.archive_read_data(a,data,len(data)); assert n>=0
                if not n: break
                chunks.append(data.raw[:n])
            rows.append((l.archive_entry_pathname(e).decode(),b''.join(chunks)))
    finally: l.archive_read_free(a)

# Deliberately invalid kernel header, exact N1-size stress fixture; never executed.
K=(b'Linux version '+RELEASE.encode()+b' fixture').ljust(37030400,b'\0')
I=elf(712616,RELEASE.encode()+b'\0'); OLD=elf(127,b'old'); T=b'Linux version '+v.RELEASE.encode()+b' fixture'; T=T.ljust(8193,b'\0')
class FixtureNative(r.Native):
    release=RELEASE
    @staticmethod
    def check_kernel(k): rd.require(sha(k)==sha(K) and len(k)==len(K),'fixture kernel identity')
    @staticmethod
    def check_init(i):
        rd.require(sha(i)==sha(I) and len(i)==len(I),'fixture init identity'); rd.static_init(i)
    @staticmethod
    def identity(): return {'synthetic_only':True,'image_sha256':sha(K),'init_sha256':sha(I)}

def main():
    with tempfile.TemporaryDirectory(prefix='synthetic-n1-method-') as td:
        root=Path(td); oldrows=[ent('etc',mode=0o40755,ino=2)]+[ent(f'etc/f{i}',bytes([i])* (i+1),ino=i+3) for i in range(18)]
        newrows=[ent('etc',mode=0o40755,ino=100)]+[ent(f'etc/f{i}',bytes([i])*(i+1),ino=101+i) for i in range(18)]
        trailer=ent('TRAILER!!!',mode=0); stockraw=b''.join(oldrows[:7])+ent('init',OLD,0o100755)+b''.join(oldrows[7:])+trailer
        template=pad(ent('.',mode=0o40755)+b''.join(newrows[:7])+ent('init',OLD,0o100755)+b''.join(newrows[7:])+trailer,512)
        stock=boot(b'not a kernel',rd.compress(stockraw),b'S'*P); tr=rd.compress(template)
        inputs={v.STOCK:stock,v.VENDOR:vendor(),v.TEST5:boot(T,tr)}
        for n,b in inputs.items(): (root/n).write_bytes(b)
        init=root/'fixture-init'; init.write_bytes(I); native=FixtureNative(K,I); pins={n:sha(b) for n,b in inputs.items()}
        with patch.multiple(v,PINS=pins,IMAGE=sha(T)), patch.multiple(r,TEST5_SIZE=len(T),TEST5_RAMDISK=len(tr),TEST5_OFFSET=P+len(pad(T)),TEST5_INIT=sha(OLD),TEST5_MEMBERS=21,TEST5_METADATA=19):
            args=argparse.Namespace(command='pack',inputs=root,image=None,init=init,init_sha256=sha(I),aosp=AOSP,out=root/'first')
            m=v.process(args,native=native); data=(args.out/v.OUTPUT).read_bytes(); saved=json.loads((args.out/'manifest.json').read_text()); assert m==saved
            args.command='verify'; args.candidate=args.out/v.OUTPUT; assert v.process(args,native=native)==m
            args.command='pack'; args.out=root/'second'; assert v.process(args,native=native)==m and (args.out/v.OUTPUT).read_bytes()==data
            ks,rs=struct.unpack_from('<II',data,8); ro=P+((ks+P-1)//P)*P; end=ro+((rs+P-1)//P)*P
            allowed=set(range(8,16))|set(range(1580,1584)); assert all(data[x]==stock[x] for x in range(P) if x not in allowed)
            assert (ks,struct.unpack_from('<I',data,1580)[0],len(data))==(len(K),0,end) and data[P:P+ks]==K and not any(data[P+ks:ro]) and not any(data[ro+rs:end])
            ram=data[ro:ro+rs]; assert ram[:4]==b'\x02\x21\x4c\x18'; raw=rd.decompress(ram); a,b=records(template),records(raw)
            assert [x[0] for x in a]==[x[0] for x in b] and len(a)==22
            for x,y in zip(a,b):
                if x[0]=='init': assert y[2]==I and x[1][:54]+x[1][62:]==y[1][:54]+y[1][62:]
                else: assert x[3]==y[3]
            assert archive_read(ram)==[(x[0],x[2]) for x in b[:-1]]
            assert m['output']['sha256']==sha(data) and m['output']['bytes']==len(data) and m['independent_unpack']=='pass'
            assert all((root/n).read_bytes()==x for n,x in inputs.items())
            print('PASS deterministic builder/readback; AOSP extraction; independent header, records, libarchive; 20 non-init records unchanged')
            print('SYNTHETIC output',len(data),sha(data),'kernel',ks,'ramdisk',rs,'offset',ro)
            def changed(off,val): return data[:off]+val+data[off+len(val):]
            def withraw(x): return boot(K,rd.compress(x))
            cases=[('magic',changed(0,b'X'),'magic'),('version',changed(40,bytes(4)),'version'),('cmdline',changed(44,b'X'),'header'),('header-pad',changed(1584,b'X'),'header'),('kernel-pad',changed(P+ks,b'X'),'padding'),('ramdisk-pad',data[:-1]+b'X','padding'),('truncated',data[:-1],'truncated'),('trailing',data+bytes(P),'trailer'),('signature',boot(K,ram,b'S'*P),'signature'),('kernel-identity',changed(P+100,b'X'),'identity'),('member-content',withraw(raw.replace(b'\x11'*18,b'Z'*18,1)),'content'),('member-metadata',withraw(raw[:6]+b'00000099'+raw[14:]),'content'),('member-order',withraw(b''.join([b[0][3],b[1][3],b[3][3],b[2][3]]+[x[3] for x in b[4:]])),'content'),('compression',boot(K,raw),'legacy'),('extra-archive',withraw(raw+raw),'trailer')]
            for name, bad, why in cases:
                try: v.verify(bad,stock,K,raw,AOSP,kernel_check=native.check_kernel,release=native.release)
                except ValueError as e: assert why in str(e),(name,str(e)); print('PASS reject',name)
                else: raise AssertionError(name)
            args.out=root/'forbidden'; init.write_bytes(I+b'x'); args.init_sha256=sha(I+b'x')
            try: v.process(args,native=native)
            except ValueError as e: assert 'fixture init identity' in str(e); print('PASS reject init identity')
            else: raise AssertionError('init identity')
            init.write_bytes(I); args.init_sha256=sha(I); (root/v.TEST5).write_bytes(inputs[v.TEST5]+b'x')
            try: v.process(args,native=native)
            except ValueError as e: assert 'SHA-256 mismatch' in str(e); print('PASS reject template identity')
            else: raise AssertionError('template identity')
            (root/v.TEST5).write_bytes(inputs[v.TEST5]); assert not args.out.exists()
            args.image=root/'not-used'
            try: v.process(args,native=native)
            except ValueError as e: assert 'exact Test 5' in str(e); print('PASS reject stock reconstruction')
            else: raise AssertionError('stock reconstruction')
            args.image=None; args.out=root/'first'
            try: v.process(args,native=native)
            except FileExistsError: print('PASS reject existing output')
            else: raise AssertionError('existing output')
            fake=root/'bad-aosp'; fake.mkdir(); (fake/'unpack_bootimg.py').write_text('raise RuntimeError')
            try: v.independent(fake,data,K,ram)
            except ValueError as e: assert 'unpacker SHA' in str(e); print('PASS reject unpacker identity')
            else: raise AssertionError('unpacker identity')
    print('PASS fixture cleanup; no real payload')
if __name__=='__main__': main()
