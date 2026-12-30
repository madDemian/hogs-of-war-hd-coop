#!/bin/bash
# make.sh PATCHED.exe [OUT_DIR] : builds ../mac/patch.json (for the Mac) and Hogs-Coop-Patch.exe (for Windows)
# PATCHED.exe = warhogs_.exe of the HD mod 1.0 (SHA-256 867c8344...). Needs mingw-w64, makensis and python3.
set -e; [ -n "$1" ] || { echo "usage: make.sh PATCHED.exe [OUT_DIR]"; exit 1; }
exe="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; cd "$(dirname "$0")"; mkdir -p "${2:-../dist}"; out="$(cd "${2:-../dist}" && pwd)"
W=$(mktemp -d); trap 'rm -rf "${W:?}"' EXIT
cp coop.c build.py "$W/"; (cd "$W"; python3 build.py "$exe" new.exe 0 1)
python3 - "$exe" "$W" "$out" <<'P'
import sys,hashlib,json
a=bytearray(open(sys.argv[1],'rb').read());W,out=sys.argv[2:];b=bytearray(open(W+'/new.exe','rb').read())
H=lambda x:hashlib.sha256(x).hexdigest()
old=H(a);assert old=='867c8344a39029b062aa1b1709f0ceaf9cec03f9c4d895fc00900b74c8074d91','not the program of the HD mod 1.0'
b[150]=0x2F  # the 32-bit game may use 4 GB of addresses instead of 2: it ran out of them in long battles
n=len(a);runs=[]
for i in range(n):
    if a[i]!=b[i]:
        if runs and runs[-1][0]+len(runs[-1][1])==i: runs[-1][1].append(b[i])
        else: runs.append([i,bytearray([b[i]])])
a[150]=0x2F;old2=H(a)
json.dump(dict(old=[old,old2],new=H(b),size=n,changes=[[i,bytes(x).hex()] for i,x in runs],tail=bytes(b[n:]).hex()),open('../mac/patch.json','w'))
open(W+'/bytes.nsh','w').write('\n'.join(f'FileSeek $0 {i}\n'+'\n'.join(f'FileWriteByte $0 {v}' for v in x) for i,x in runs))
open(W+'/tail.bin','wb').write(b[n:])
open(W+'/sums.nsh','w').write(f'!define OLD0 {old}\n!define OLD {old2}\n!define NEW {H(b)}\n!define OLDSIZE {n}\n')
print('changed bytes',sum(len(x) for _,x in runs),'added',len(b)-n)
P
LC_ALL=en_US.UTF-8 makensis -V2 -INPUTCHARSET UTF8 -DW="$W" -DOUT="$out/Hogs-Coop-Patch.exe" patch.nsi
