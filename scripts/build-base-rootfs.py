#!/usr/bin/env python3
"""Resolve ULoong apt base-system dependency closure and unpack deb files into
a NEW rootfs (no root, no maintainer scripts). Based on build-rootfs.py.
Produces a bootable-capable base: init/systemd, shell, coreutils, apt, modules.
"""
import re,os,sys,subprocess,urllib.request,gzip

BASE='https://uloong.loongfans.cn/uloong'
HERE=os.path.dirname(os.path.abspath(__file__))
PKG=os.path.join(HERE,'Packages')
OUTROOT=sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'live-rootfs')
DEBS=os.path.join(HERE,'base-debs')
os.makedirs(DEBS,exist_ok=True); os.makedirs(OUTROOT,exist_ok=True)

recs={}
for r in open(PKG,errors='replace').read().split('\n\n'):
    m=re.search(r'^Package: (\S+)',r,re.M)
    if not m: continue
    name=m.group(1); d={'name':name}
    for k in ['Version','Depends','Pre-Depends','Provides','Filename','Architecture','Essential']:
        mm=re.search(r'^'+k+r': (.+)',r,re.M)
        if mm: d[k]=mm.group(1).strip()
    recs[name]=d
provides={}
for n,d in recs.items():
    for p in d.get('Provides','').split(','):
        p=p.strip().split()[0] if p.strip() else ''
        if p: provides.setdefault(p,[]).append(n)
def parse_dep(s):
    out=[];cur='';depth=0
    for ch in s:
        if ch=='(':depth+=1
        elif ch==')':depth-=1
        if ch==',' and depth==0: out.append(cur.strip());cur=''
        else:cur+=ch
    if cur.strip():out.append(cur.strip())
    return out
def resolve(token):
    t=token.strip(); t=re.sub(r'\s*\(.*?\)\s*','',t); t=re.sub(r':\w+','',t); t=t.strip()
    if not t:return None
    if t in recs:return t
    if t in provides:return provides[t][0]
    return None
seen=set();queue=[];missing=set()
def add(name):
    if name in seen:return
    seen.add(name);queue.append(name)

# Base system top set: everything debootstrap would install plus live-ISO needs.
top=sys.argv[2:] or [
 # essential / init
 'base-files','base-passwd','bash','coreutils','dash','diffutils','dpkg','e2fsprogs',
 'findutils','grep','gzip','hostname','init','libc-bin','libc6','libgcc-s1',
 'login','mount','ncurses-bin','passwd','perl-base','sed','sysvinit-utils','tar','util-linux',
 'systemd','systemd-sysv','libpam-systemd','dbus',
 # shell tools / package mgmt
 'apt','apt-utils','gnupg','ca-certificates','debian-archive-keyring',
 'apt-transport-https',' software-properties-common'.strip(),'python3',
 # networking / live
 'iproute2','netplan.io','isc-dhcp-client' if 'isc-dhcp-client' in recs else 'dhcpcd-base',
 'iputils-ping' if 'iputils-ping' in recs else 'busybox-static',
 'procps','psmisc','less','vim-tiny','nano',
 # initramfs / firmware
 'initramfs-tools','kmod','dracut','linux-base','linux-libc-dev',
 # locales / misc
 'locales','tzdata','adduser','sudo','useradd',
]
for t in top:
    r=resolve(t)
    if r:add(r)
    else:missing.add(t)
i=0
while i<len(queue):
    name=queue[i];i+=1
    d=recs[name]
    for field in ['Pre-Depends','Depends']:
        for clause in parse_dep(d.get(field,'')):
            alts=[x.strip() for x in clause.split('|')]
            chosen=None
            for a in alts:
                r=resolve(a)
                if r:chosen=r;break
            if chosen:add(chosen)
            elif alts and not any(':' in a for a in alts):missing.add(clause)
print(f'closure: {len(queue)} packages, {len(missing)} unresolved',flush=True)
if missing:print('  MISSING sample:',sorted(missing)[:25],flush=True)
for idx,name in enumerate(queue,1):
    d=recs[name];fn=d.get('Filename')
    if not fn:continue
    base=os.path.basename(fn);path=os.path.join(DEBS,base)
    if not os.path.exists(path):
        try:
            req=urllib.request.Request(BASE+'/'+fn,headers={'User-Agent':'uloong-base'})
            data=urllib.request.urlopen(req,timeout=120).read()
            open(path,'wb').write(data)
        except Exception as e:
            print(f'  DOWNLOAD FAIL {name}: {e}',flush=True);continue
    try:
        members=subprocess.check_output(['ar','t',path],text=True).split()
        data_m=next((m for m in members if m.startswith('data.tar')),None)
        if not data_m:continue
        raw=subprocess.check_output(['ar','p',path,data_m])
        if data_m.endswith('.zst'):dec=subprocess.run(['zstd','-dc'],input=raw,stdout=subprocess.PIPE).stdout
        elif data_m.endswith('.xz'):dec=subprocess.run(['xz','-dc'],input=raw,stdout=subprocess.PIPE).stdout
        elif data_m.endswith('.gz'):dec=gzip.decompress(raw)
        else:dec=raw
        subprocess.run(['tar','-xf','-','-C',OUTROOT],input=dec,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f'  EXTRACT FAIL {name}: {e}',flush=True)
    if idx%25==0:print(f'  {idx}/{len(queue)}',flush=True)
print('base rootfs ready:',OUTROOT,flush=True)
