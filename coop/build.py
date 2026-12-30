"""build.py PATCHED.exe OUT.exe NATION_A NATION_B [-DSEED=n ...]: adds coop.c to the game's program.
PATCHED.exe = warhogs_.exe after the HD mod 1.0. Run by make.sh; needs i686-w64-mingw32-gcc."""
import struct,subprocess,re,sys
src,out,na,nb=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
VA=0x55E000;R=['eax','ecx','edx','ebx','esp','ebp','esi','edi']
d=bytearray(open(src,'rb').read());off=lambda a:0x400+a-0x401000
pe=struct.unpack_from('<I',d,60)[0];n=struct.unpack_from('<H',d,pe+6)[0];sec=pe+24+struct.unpack_from('<H',d,pe+20)[0]
assert n==5 and struct.unpack_from('<I',d,pe+80)[0]==VA-0x400000,hex(struct.unpack_from('<I',d,pe+80)[0])
SITES=[0x441d12,0x441fe5,0x442230,0x442289,0x442a27,0x443157,0x448fd0,0x4490e0,0x449223,0x4495f0,0x4496b2,0x4498c5,0x449991,0x449a81,0x449b74,0x44a80d]
asm=['.intel_syntax noprefix','.text']
def reg(a):
    b=d[off(a):off(a)+8]
    assert b[0]==0x39 and b[1]>>6==2 and struct.unpack('<I',b[2:6])[0]==0x194 and (b[6]==0x74 or b[6:8]==b'\x0f\x84'),(hex(a),b.hex())
    assert b[1]&7!=4;return R[b[1]&7],R[b[1]>>3&7]
def body(l,x,y):
    return [f'{l}:',f'cmp [{x}+0x194],{y}','je 9f','cmp dword ptr [_coop_on],0','je 8f','cmp byte ptr [0x51ABC8],0','je 8f',f'push {x}',f'mov {x},[{x}+0x194]',f'test {x},{x}','je 7f',f'cmp dword ptr [{x}],0x4bc690','jne 7f',f'pop {x}',f'cmp dword ptr [{y}],0x4bc690','jmp 9f',f'7: pop {x}','8: cmp esp,0','9: ret']
for a in SITES: asm+=[f'.globl _s_{a:x}']+body(f'_s_{a:x}',*reg(a))
# 447762: eax = owner; the game compares it with ecx: an allied computer reads as ecx itself
assert d[off(0x447762):off(0x447762)+8]==bytes.fromhex('8b87940100003bc1')
asm+=['.globl _s_447762','_s_447762:','cmp [edi+0x194],ecx']+body('x','edi','ecx')[2:-1]+['9: mov eax,[edi+0x194]','jne 1f','mov eax,ecx','1: ret']
a=0x446e47;assert d[off(a):off(a)+8]==bytes.fromhex('c744241802000000')
# the bots' marksmanship: 2 of 6 in the game's battles of several teams; 6, its best, in the co-operative one
asm+=['.globl _s_skill','_s_skill:','mov dword ptr [esp+0x1c],2','cmp dword ptr [_coop_on],0','je 1f','cmp byte ptr [0x51ABC8],0','je 1f','mov dword ptr [esp+0x1c],6','1: ret']
asm+=['.globl _s_tick','_s_tick:','pushad','call _coop_tick','popad','ret','.globl _s_turn','_s_turn:','pushad','call _coop_turn','popad','ret']
# a pause for thought runs ticks inside a tick, by the clock on the wall: none in a co-operative battle
asm+=['.globl _s_think','_s_think:','cmp dword ptr [_coop_on],0','je 1f','cmp byte ptr [0x51ABC8],0','je 1f','ret','1: push ebp','push esi','push edi','call dword ptr [0x54f654]','push 0x448ed9','ret']
open('s.s','w').write('\n'.join(asm)+'\n')
cc='i686-w64-mingw32-gcc';run=lambda *a:subprocess.run(a,check=True,capture_output=True,text=True).stdout
run(cc,'-Os','-ffreestanding','-fno-builtin','-fno-asynchronous-unwind-tables','-mno-sse','-mno-stack-arg-probe',f'-DNATION_A={na}',f'-DNATION_B={nb}',*sys.argv[5:],'-c','coop.c')
run(cc,'-c','s.s')
open('l.ld','w').write('SECTIONS{ . = 0x%X; .coop : { *(.text*) *(.rdata*) *(.data*) *(.bss*) *(COMMON) } /DISCARD/ : { *(*) } }'%VA)
run(cc,'-nostdlib','-Wl,-T,l.ld,--image-base,0x400000,-e,_coop_teams','-o','c.exe','coop.o','s.o')
run('i686-w64-mingw32-objcopy','-O','binary','-j','.coop','c.exe','c.bin')
sym={l.split()[2]:int(l.split()[0],16) for l in run('i686-w64-mingw32-nm','c.exe').splitlines() if len(l.split())==3}
b=open('c.bin','rb').read();raw=(len(b)+511)//512*512;assert raw<=0x1000
def call(a,to,ln=5):
    d[off(a):off(a)+ln]=b'\xe8'+struct.pack('<i',to-a-5)+b'\x90'*(ln-5)
# teams: a jump-through that first runs the game's own FUN_0042EC80
stub=len(b);b+=b'\xe8'+struct.pack('<i',0x42ec80-(VA+stub)-5)+b'\xe9'+struct.pack('<i',sym['_coop_teams']-(VA+stub+5)-5)
raw=(len(b)+511)//512*512
for a in(0x42ebca,0x42ec67):
    assert d[off(a)]==0xe8 and struct.unpack_from('<i',d,off(a)+1)[0]+a+5==0x42ec80;call(a,VA+stub)
a=0x48f7e1;assert d[off(a)]==0xe8 and struct.unpack_from('<i',d,off(a)+1)[0]+a+5==0x4966a0
call(a,next(v for k,v in sym.items() if 'coop_result' in k))
for a in SITES+[0x447762]: call(a,sym[f'_s_{a:x}'],6)
call(0x446e47,sym['_s_skill'],8)
def was(a,h): assert d[off(a):off(a)+len(h)//2]==bytes.fromhex(h),(hex(a),d[off(a):off(a)+len(h)//2].hex())
was(0x47fb10,'84c075108b89fc040000e8d1d30000a378085200');call(0x47fb10,sym['_s_tick'],20)
was(0x48f4e5,'891d78085200');call(0x48f4e5,sym['_s_turn'],6)
was(0x449f2b,'ff1554f65400');call(0x449f2b,sym['_coop_time'],6)
was(0x46389f,'e89cd80100');call(0x46389f,sym['_coop_now'])
was(0x448ed0,'555657ff1554f65400');call(0x448ed0,sym['_s_think'],9);d[off(0x448ed0)]=0xe9
was(0x4ae3c0,'8b4424046a0150');call(0x4ae3c0,sym['_coop_new']);d[off(0x4ae3c0)]=0xe9
end=max(struct.unpack_from('<I',d,sec+40*i+20)[0]+struct.unpack_from('<I',d,sec+40*i+16)[0] for i in range(n));assert end<=len(d)
if len(d)%512:d+=b'\0'*(512-len(d)%512)
p=len(d);d+=b.ljust(raw,b'\0')
struct.pack_into('<8s4I3I',d,sec+40*n,b'.coop',0x1000,VA-0x400000,raw,p,0,0,0)
struct.pack_into('<I',d,sec+40*n+36,0xE0000060)
struct.pack_into('<H',d,pe+6,n+1);struct.pack_into('<I',d,pe+80,VA-0x400000+0x1000)
for x in sys.argv[5:]:
    if x.startswith('-DSEED='):was(0x42eb47,'e894f80700');d[off(0x42eb47):off(0x42eb47)+5]=b'\xb8'+struct.pack('<I',int(x[7:]))
open(out,'wb').write(d);print('blob',len(b),'exe',len(d),{k:hex(v) for k,v in sym.items() if 'coop' in k})
