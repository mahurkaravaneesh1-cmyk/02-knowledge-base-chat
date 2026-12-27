import argparse,re
from pathlib import Path
from provider import chat

def read_file(p):
    if p.suffix.lower()==".pdf":
        try:
            from pypdf import PdfReader
            return "\n".join(x.extract_text() or "" for x in PdfReader(str(p)).pages)
        except ImportError: raise RuntimeError("PDF support requires pypdf: pip install pypdf")
    return p.read_text(encoding="utf-8",errors="ignore")

def words(s): return set(re.findall(r"[a-z0-9_]{2,}",s.lower()))
def split_chunks(s,size=1100,overlap=160):
    s=re.sub(r"\s+"," ",s).strip(); out=[]; start=0
    while start<len(s):
        end=min(len(s),start+size); out.append(s[start:end])
        if end==len(s): break
        start=end-overlap
    return out

def main():
    p=argparse.ArgumentParser(); p.add_argument("folder"); a=p.parse_args()
    index=[]
    for f in Path(a.folder).rglob("*"):
        if f.is_file() and f.suffix.lower() in {".txt",".md",".pdf"}:
            try:
                for n,c in enumerate(split_chunks(read_file(f)),1): index.append((str(f),n,c,words(c)))
            except Exception as e: print("Skipping",f,e)
    if not index: raise SystemExit("No supported readable files found.")
    print(f"Indexed {len(index)} chunks. Ask a question; /exit quits.")
    while True:
        q=input("\nQuestion> ").strip()
        if q.lower() in {"/exit","exit","quit"}: break
        qt=words(q); ranked=sorted(index,key=lambda x:len(qt & x[3]),reverse=True)
        hits=[x for x in ranked[:5] if qt & x[3]]
        if not hits: print("No matching passages. Try different keywords."); continue
        ctx="\n\n".join(f"[{f}, chunk {n}]\n{c}" for f,n,c,_ in hits)
        try: print("\n"+chat([{"role":"user","content":f"Answer only from this context. If unknown, say so. Cite filenames.\n\n{ctx}\n\nQuestion: {q}"}],"You are a careful document analyst. Do not invent facts."))
        except RuntimeError as e: print("Provider error:",e)
if __name__=="__main__": main()
