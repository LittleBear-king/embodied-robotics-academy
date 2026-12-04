"""No model or third-party packages. Targets are explicitly aligned to logits."""
import json
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class Token:
    doc: int
    pos: int
    text: str

def pack(documents):
    return [Token(d, i, t) for d, seq in enumerate(documents)
            for i, t in enumerate(["<B>"] + list(seq) + ["<E>"])]

def rows(tokens, isolate_loss=True, isolate_context=True, window=None):
    out = []
    for i, tok in enumerate(tokens):
        following = tokens[i+1] if i+1 < len(tokens) else None
        keep = bool(following and (not isolate_loss or tok.doc == following.doc))
        visible = [j for j, t in enumerate(tokens[:i+1])
                   if (not isolate_context or t.doc == tok.doc)
                   and (window is None or i-j < window)]
        out.append(dict(slot=i, doc=tok.doc, pos=tok.pos, input=tok.text,
                        target=following.text if keep else None, visible=visible))
    return out

def proxy_nll(tokens, isolate_context):
    # A fixed, normalized binary predictor at the B query preceding 甲/乙.
    # A sentinel in an unrelated prior document changes p(甲).
    row = next(r for r in rows(tokens,True,isolate_context)
               if r["doc"] == 1 and r["pos"] == 0)
    p = .9 if any(tokens[j].text == "红" for j in row["visible"]) else .5
    return -math.log(p if row["target"] == "甲" else 1-p)

def main():
    a = pack([["红","灯"],["甲"]])
    b = pack([["蓝","灯"],["甲"]])
    print(json.dumps(dict(table=rows(a),unmasked=rows(a,False,False),
        isolated_loss=[proxy_nll(x,True) for x in [a,b]],
        concatenated_loss=[proxy_nll(x,False) for x in [a,b]]),
        ensure_ascii=False, indent=2))
if __name__ == "__main__":
    main()
