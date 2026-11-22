
import json, sys, bm25s
inp = json.load(open(sys.argv[1])); out = {}
for item in inp:
    docs = item["docs"]
    r = bm25s.BM25(method="lucene"); r.index(bm25s.tokenize(docs, show_progress=False), show_progress=False)
    for cid, q in item["queries"]:
        qt = bm25s.tokenize([q], show_progress=False)
        res, sc = r.retrieve(qt, k=len(docs), show_progress=False)
        idx = [int(i) for i in res[0]]; s = [float(x) for x in sc[0]]
        order = sorted(range(len(idx)), key=lambda j: (-s[j], idx[j]))
        out[cid] = [item["ids"][idx[j]] for j in order]
json.dump(out, open(sys.argv[2], "w"))
