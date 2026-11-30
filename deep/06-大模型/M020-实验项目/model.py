"""M020 offline teaching exercise: one-code-point unigram and bigram."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from math import exp, isclose, log
from pathlib import Path
import random

UNK, BOS, EOS = 0, 1, 2

def read_lines(path):
    raw=path.read_bytes()
    text=raw.decode("utf-8",errors="strict")
    if "\r" in text or text.startswith(chr(0xFEFF)):
        raise ValueError("fixture expects UTF-8 without BOM and LF separators")
    content=text[:-1] if text.endswith("\n") else text
    if not content:
        raise ValueError("empty input")
    lines=content.split("\n")
    if any(not line for line in lines):
        raise ValueError("empty document outside stated fixture contract")
    return lines,hashlib.sha256(raw).hexdigest()

def fit(train,alpha):
    if not 0<alpha<=10 or not train:
        raise ValueError("positive finite alpha <= 10 and nonempty train required")
    chars=sorted(set("".join(train)))
    vocab={c:i for i,c in enumerate(chars,3)}
    uni=Counter()
    bi=defaultdict(Counter)
    for text in train:
        previous=BOS
        for nxt in [*(vocab[c] for c in text), EOS]:
            uni[nxt]+=1
            bi[previous][nxt]+=1
            previous=nxt
    return vocab,uni,bi,alpha

def evaluate(model,rows):
    vocab,uni,bi,alpha=model
    legal=set(vocab.values())|{UNK,EOS}
    def prob(counter,token):
        return (counter[token]+alpha)/(sum(counter.values())+alpha*len(legal))
    report=[]
    for idx,line in enumerate(rows,1):
        ids=[vocab.get(c,UNK) for c in line]
        prev=BOS
        sums=[0.,0.]
        for x in [*ids,EOS]:
            sums[0]-=log(prob(uni,x))
            sums[1]-=log(prob(bi.get(prev,Counter()),x))
            prev=x
        report.append({"document":idx,"events":len(ids)+1,"unknown_codepoints":ids.count(UNK),
                       "utf8_bytes":len(line.encode()),"nll_sum_1":sums[0],"nll_sum_2":sums[1]})
    count=sum(rec["events"] for rec in report)
    s1=sum(rec["nll_sum_1"] for rec in report)/count
    s2=sum(rec["nll_sum_2"] for rec in report)/count
    return {"events":count,"unknown_codepoints":sum(x["unknown_codepoints"] for x in report),
            "nll_1":s1,"nll_2":s2,"ppl_1":exp(s1),"ppl_2":exp(s2),"by_document":report}

def generate(model,seed,limit=32):
    vocab,_,bi,alpha=model
    chars={i:c for c,i in vocab.items()}
    alphabet=[UNK,EOS,*sorted(chars)]
    rng=random.Random(seed)
    out=[]
    prev=BOS
    for _ in range(limit):
        row=bi.get(prev,Counter())
        nxt=rng.choices(alphabet,weights=[row[i]+alpha for i in alphabet],k=1)[0]
        if nxt==EOS:
            return "".join(out),"eos"
        out.append(chars.get(nxt,"〈未知〉"))
        prev=nxt
    return "".join(out),"limit"

def snapshot(m):
    vocab,u,b,alpha=m
    return {"codepoint_to_id":vocab,"special":{"UNK":UNK,"BOS":BOS,"EOS":EOS},
            "unigram":sorted(u.items()),"bigram":sorted((k,sorted(v.items())) for k,v in b.items()),
            "alpha":alpha,"contract":"strict utf8 LF; Unicode code points; no normalization; EOS counted"}

def self_test():
    model=fit(["ab","ab"],.5)
    v,u,b,a=model
    na,nb=v["a"],v["b"]
    assert u=={na:2,nb:2,EOS:2}
    assert b[BOS]=={na:2} and b[na]=={nb:2} and b[nb]=={EOS:2}
    q=evaluate(model,["ab","x"])
    assert q["events"]==5 and q["unknown_codepoints"]==1
    assert isclose(q["by_document"][0]["nll_sum_2"],-3*log(2.5/4))
    assert generate(model,5)==generate(model,5)
    assert generate(model,1,0)==("","limit")
    assert UNK not in u and BOS not in u
    print("self-test: conditional counts, unknown, event count, hand math and generation passed")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--train",type=Path)
    parser.add_argument("--holdout",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--alpha",type=float,default=.5)
    parser.add_argument("--seed",type=int,default=11)
    args=parser.parse_args()
    if args.self_test:
        self_test()
        return
    if not all((args.train,args.holdout,args.out)):
        parser.error("provide --train, --holdout and --out")
    train,h1=read_lines(args.train)
    holdout,h2=read_lines(args.holdout)
    if set(train)&set(holdout):
        raise ValueError("exact text leakage across the fixture splits")
    model=fit(train,args.alpha)
    report=evaluate(model,holdout)
    sample,stop=generate(model,args.seed)
    payload={"train_documents":len(train),"holdout_documents":len(holdout),
             "source_sha256":{"train":h1,"holdout":h2},"model":snapshot(model),"metrics":report,
             "generation":{"seed":args.seed,"sample":sample,"stop":stop}}
    with args.out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(payload,f,ensure_ascii=False,sort_keys=True,indent=2)
        f.write("\n")
    print("held-out events",report["events"],"unknown",report["unknown_codepoints"])
    print(f"unigram NLL {report['nll_1']:.6f}; bigram NLL {report['nll_2']:.6f}")

if __name__=="__main__":
    main()
