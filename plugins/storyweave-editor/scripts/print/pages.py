import subprocess,json,re,sys
P=sys.argv[1]
n=int(re.search(r'Pages:\s+(\d+)',subprocess.run(['pdfinfo',P+'pass1.pdf'],capture_output=True,text=True).stdout).group(1))
ids=json.load(open(P+'ids.json')); pages={}; body0=None
for i in range(1,n+1):
    t=subprocess.run(['pdftotext','-f',str(i),'-l',str(i),P+'pass1.pdf','-'],capture_output=True,text=True).stdout
    t=re.sub(r'\s+',' ',t)
    if body0 is None and '본문 전체 · 2차 편집본' in t: body0=i
    if body0 is None: continue
    for x in ids:
        if x not in pages and re.search(r'검토 '+x+r'(?!\d)',t): pages[x]=i
json.dump(pages,open(P+'pages.json','w'))
print('pages',n,'body starts',body0,'found',len(pages),'/',len(ids),'missing',[x for x in ids if x not in pages])
