import json,re,sys
P=json.load(open("pages.json",encoding="utf-8"))
for a in sys.argv[1:]:
    k,_,n=a.partition(":"); print("\n=====",k); print(re.sub(r"\s*\n\s*","\n",re.sub(r"</?(h\d|p|li|tr|ul)[^>]*>","\n",P[k])).replace("<b>","").replace("</b>","")[:int(n or 2000)])
