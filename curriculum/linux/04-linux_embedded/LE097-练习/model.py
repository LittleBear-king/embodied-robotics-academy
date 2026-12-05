import json
from pathlib import Path

MATRIX = {"parser":("desktop","P1",1),"boot":("model","M1",2),
          "recovery":("board","B1",4),"deadline":("board","D1",3)}
LAYERS = ("desktop","model","board")
FIXTURES = ("P1","M1","B1","D1")


def project(cards):
    if type(cards) is not list:
        raise ValueError("batch schema")
    results = {name:set() for name in MATRIX}
    rejected = []
    for i, card in enumerate(cards):
        if type(card) is not list or len(card) != 7:
            raise ValueError("card schema")
        claim, layer, fixture, subject, state, lo, hi = card
        if (type(claim) is not str or claim not in MATRIX or layer not in LAYERS
                or fixture not in FIXTURES or subject not in ("A","B")
                or state not in ("observed","not-run") or type(lo) is not int
                or type(hi) is not int or not 0 <= lo <= hi <= 9):
            raise ValueError("field schema")
        expected_layer, expected_fixture, threshold = MATRIX[claim]
        reasons = []
        if layer != expected_layer:
            reasons.append("layer")
        if fixture != expected_fixture:
            reasons.append("fixture")
        if subject != "A":
            reasons.append("subject")
        if state != "observed":
            reasons.append("not-run")
        if reasons:
            rejected.append([i,reasons])
        else:
            band = ("within" if hi <= threshold else "outside" if lo > threshold else "straddles")
            results[claim].add(band)
    return {"cells":{k:("missing" if not v else next(iter(v)) if len(v)==1 else "mixed")
                     for k,v in results.items()},
            "bands":{k:sorted(v) for k,v in results.items()},
            "excluded":rejected,"actual_board_validation":"not-run","permits_real_action":False}


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([project(rows) for rows in data], sort_keys=True, indent=2))
