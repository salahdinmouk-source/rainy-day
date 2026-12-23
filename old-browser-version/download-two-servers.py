"""Downloads (or finishes downloading) the library files. Safe to stop and run again."""
import sys,re,os,hashlib,time,threading,urllib.request,urllib.error,msvcrt
from concurrent.futures import ThreadPoolExecutor
APP=os.path.dirname(os.path.abspath(__file__))
dest=os.path.join(os.path.dirname(APP),'library')
FILES=[
    ('nhs.uk_en_medicines_2026-09b', 'https://lb.download.kiwix.org/zim/zimit/nhs.uk_en_medicines_2026-09b.zim', 15323136),
    ('usda-2015_en_2025-04', 'https://lb.download.kiwix.org/zim/other/usda-2015_en_2025-04.zim', 19787776),
    ('zimgit-water_en_2024-08', 'https://lb.download.kiwix.org/zim/other/zimgit-water_en_2024-08.zim', 20925440),
    ('sustainability.stackexchange.com_en_all_2026-10', 'https://lb.download.kiwix.org/zim/stack_exchange/sustainability.stackexchange.com_en_all_2026-10.zim', 27687936),
    ('zimgit-knots_en_2024-08', 'https://lb.download.kiwix.org/zim/other/zimgit-knots_en_2024-08.zim', 27945984),
    ('irp.fas.org_en_military-medicine_2026-10', 'https://lb.download.kiwix.org/zim/zimit/irp.fas.org_en_military-medicine_2026-10.zim', 64986112),
    ('zimgit-medicine_en_2024-08', 'https://lb.download.kiwix.org/zim/other/zimgit-medicine_en_2024-08.zim', 70179840),
    ('ham.stackexchange.com_en_all_2026-10', 'https://lb.download.kiwix.org/zim/stack_exchange/ham.stackexchange.com_en_all_2026-10.zim', 77109248),
    ('zimgit-food-preparation_en_2025-04', 'https://lb.download.kiwix.org/zim/other/zimgit-food-preparation_en_2025-04.zim', 97822720),
    ('gardenology.org_en_all_full_2026-12', 'https://lb.download.kiwix.org/zim/other/gardenology.org_en_all_full_2026-12.zim', 113752064),
    ('outdoors.stackexchange.com_en_all_2026-10', 'https://lb.download.kiwix.org/zim/stack_exchange/outdoors.stackexchange.com_en_all_2026-10.zim', 141820928),
    ('cooking.stackexchange.com_en_all_2026-10', 'https://lb.download.kiwix.org/zim/stack_exchange/cooking.stackexchange.com_en_all_2026-10.zim', 238098432),
    ('mechanics.stackexchange.com_en_all_2026-10', 'https://lb.download.kiwix.org/zim/stack_exchange/mechanics.stackexchange.com_en_all_2026-10.zim', 341672960),
    ('cd3wdproject.org_en_all_2026-11', 'https://lb.download.kiwix.org/zim/zimit/cd3wdproject.org_en_all_2026-11.zim', 572638208),
    ('appropedia_en_all_maxi_2026-02', 'https://lb.download.kiwix.org/zim/other/appropedia_en_all_maxi_2026-02.zim', 581642240),
    ('zimgit-post-disaster_en_2024-05', 'https://lb.download.kiwix.org/zim/other/zimgit-post-disaster_en_2024-05.zim', 644666368),
    ('solar.lowtechmagazine.com_mul_all_2025-01', 'https://lb.download.kiwix.org/zim/zimit/solar.lowtechmagazine.com_mul_all_2025-01.zim', 700556288),
    ('energypedia_en_all_nopic_2026-06', 'https://lb.download.kiwix.org/zim/other/energypedia_en_all_nopic_2026-06.zim', 722590720),
    ('gardening.stackexchange.com_en_all_2026-10', 'https://lb.download.kiwix.org/zim/stack_exchange/gardening.stackexchange.com_en_all_2026-10.zim', 933097472),
    ('diy.stackexchange.com_en_all_2026-10', 'https://lb.download.kiwix.org/zim/stack_exchange/diy.stackexchange.com_en_all_2026-10.zim', 2086025216),
    ('mdwiki_en_all_maxi_2025-11', 'https://lb.download.kiwix.org/zim/other/mdwiki_en_all_maxi_2025-11.zim', 2302838784),
    ('ifixit_en_all_2026-12', 'https://lb.download.kiwix.org/zim/ifixit/ifixit_en_all_2026-12.zim', 4261438464),
    ('wikipedia_en_top1m_nopic_2026-11', 'https://lb.download.kiwix.org/zim/wikipedia/wikipedia_en_top1m_nopic_2026-11.zim', 23279095808),
]
found={w:(u,n) for w,u,n in FILES}
UA={'User-Agent':'curl/8'}
def sha_expected(url):
    t=urllib.request.urlopen(urllib.request.Request(url+'.sha256',headers=UA),timeout=60).read().decode()
    m=re.search(r'\b[0-9a-f]{64}\b',t); return m.group(0)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while b:=f.read(1<<22): h.update(b)
    return h.hexdigest()
PIECE=16<<20
def fast(url,part,size):
    """Fetches the rest of a big file in pieces, from two servers at once. Pieces are written strictly in order, so the .part file can always be continued."""
    rest=url.split('lb.download.kiwix.org/')[1]
    dutch,wikimedia='https://ftp.nluug.nl/pub/kiwix/'+rest,'https://dumps.wikimedia.org/kiwix/'+rest
    with urllib.request.urlopen(urllib.request.Request(wikimedia,headers=dict(UA,Range='bytes=0-0')),timeout=30) as r: size=int(r.headers['Content-Range'].split('/')[1])  # the list above is rounded
    start=os.path.getsize(part) if os.path.exists(part) else 0
    if start>=size: return
    go=threading.Condition(); ready={}; state={'next':start,'write':start,'bad':0,'stop':False}
    def worker(server):
        while True:
            with go:
                while not state['stop'] and state['next']<size and state['next']-state['write']>=PIECE*14: go.wait(1)  # stay close to what is written: memory
                if state['stop'] or state['next']>=size: return
                at=state['next']; state['next']=end=min(size,at+PIECE)
            u=server
            while not state['stop']:
                try:
                    with urllib.request.urlopen(urllib.request.Request(u,headers=dict(UA,Range=f'bytes={at}-{end-1}')),timeout=30) as r:
                        if r.status!=206: raise IOError(f'answer {r.status}')
                        b=r.read()
                    if len(b)!=end-at: raise IOError('cut short')
                    with go: ready[at]=b; state['bad']=0; go.notify_all()
                    break
                except Exception as x:
                    with go:
                        state['bad']+=1
                        if state['bad']>40: state['stop']=True; go.notify_all(); return
                    print('retry piece',at>>20,repr(x)[:90],flush=True); u=dutch if u==wikimedia else wikimedia; time.sleep(3)
    crew=[threading.Thread(target=worker,args=(u,),daemon=True) for u in (wikimedia,dutch,wikimedia,dutch,dutch,dutch)]
    for t in crew: t.start()
    told=time.time(); before=start
    try:
        with open(part,'ab') as f:
            while state['write']<size:
                with go:
                    while state['write'] not in ready and not state['stop']: go.wait(1)
                    if state['write'] not in ready: raise IOError('both servers stopped answering')
                    b=ready.pop(state['write'])
                f.write(b); f.flush()
                with go: state['write']+=len(b); go.notify_all()
                if time.time()-told>60:
                    v=(state['write']-before)/(time.time()-told); print(f"{state['write']/1e9:.2f} of {size/1e9:.2f} GB, {v/1e6:.1f} MB/s, about {(size-state['write'])/max(v,1)/60:.0f} minutes left",flush=True); told=time.time(); before=state['write']
    finally:
        with go: state['stop']=True; go.notify_all()

def get(w):
    url,_=found[w]; out=os.path.join(dest,w+'.zim'); part=out+'.part'
    if os.path.exists(out): return w,'already there'
    err=None; want=None; fails=0; last=-1; tries=0
    urls=[url.replace('https://lb.download.kiwix.org/','https://ftp.nluug.nl/pub/kiwix/'),url]
    while fails<60:
        try:
            want=want or sha_expected(url)
            have=os.path.getsize(part) if os.path.exists(part) else 0
            fails=0 if have>last else fails+1; last=have
            if found[w][1]>3e9:
                fast(url,part,found[w][1]); have=os.path.getsize(part); fails=0
            h=dict(UA)
            if have: h['Range']=f'bytes={have}-'
            try: r=urllib.request.urlopen(urllib.request.Request(urls[tries%2 if fails else 0],headers=h),timeout=45)
            except urllib.error.HTTPError as x:
                if x.code!=416: raise
                r=None
            if r:
                with r,open(part,'ab' if have and r.status==206 else 'wb') as f:
                    n=0
                    while b:=r.read1(1<<20):
                        f.write(b)
                    if r.length: raise IOError('cut short')
            got=sha(part)
            if got!=want: os.remove(part); raise IOError('checksum mismatch')
            os.replace(part,out); print('OK',w,round(os.path.getsize(out)/1e9,2),'GB',flush=True); return w,'ok'
        except Exception as x:
            err=x; tries+=1; fails+=1; last=os.path.getsize(part) if os.path.exists(part) and last<0 else last; print('retry',w,fails,repr(x)[:120],flush=True); time.sleep(min(60,3*fails))
    return w,'FAILED '+repr(err)
os.makedirs(dest,exist_ok=True)
lock=open(os.path.join(APP,'download.lock'),'w')
try: msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
except OSError: print('The download is already running in another window.'); sys.exit(2)
print(len(FILES),'files,',round(sum(n for _,_,n in FILES)/1e9,1),'GB in total. Files already finished are skipped.',flush=True)
with ThreadPoolExecutor(3) as ex: res=list(ex.map(get,[w for w,_,_ in FILES]))
bad=[w for w,r in res if r.startswith('FAILED')]
if os.path.exists(os.path.join(APP,'index_manuals.py')):
    print('Making the manuals searchable...',flush=True)
    import subprocess; subprocess.run([sys.executable,os.path.join(APP,'index_manuals.py')])
print('ALL DONE' if not bad else 'NOT FINISHED, run this again: '+', '.join(bad),flush=True)
sys.exit(bool(bad))
