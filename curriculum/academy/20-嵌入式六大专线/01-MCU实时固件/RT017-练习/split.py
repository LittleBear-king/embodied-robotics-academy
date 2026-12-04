import unittest


def union_spans(rows, *, source, window):
    left,right=window
    if not left<right:
        raise ValueError("invalid observation window")
    local=[]
    for a,b,mask in rows:
        if not left<=a<b<=right or not mask:
            raise ValueError("invalid mask record")
        if source in mask:
            local.append((a,b))
    merged=[]
    for a,b in sorted(local):
        if merged and a<=merged[-1][1]:
            old,prev=merged[-1]
            merged[-1]=(old,max(prev,b))
        else:
            merged.append((a,b))
    return tuple(merged),sum(b-a for a,b in merged),max((b-a for a,b in merged),default=0)


def compare(*, start, copy, process, publish, split, covered=True):
    if any(type(k) is not int or k<0 for k in (start,copy,process,publish)):
        raise ValueError("invalid duration")
    work_end=start+copy+process+publish
    if not covered:
        return "unknown",None
    if split:
        spans=((start,start+copy),(start+copy+process,work_end))
    else:
        spans=((start,work_end),)
    rows=[(a,b,("A",)) for a,b in spans if b>a]
    return "bounded-fixture",union_spans(rows,source="A",window=(0,work_end+1))


def publish_copy(snapshot, current_generation):
    version, values = snapshot
    if not isinstance(values,tuple) or any(type(k) is not int for k in values):
        raise ValueError("snapshot must be independent integer values")
    if version!=current_generation:
        return "stale",None
    return "published",sum(values)


class Tests(unittest.TestCase):
    def test_split_and_adjacent(self):
        p=dict(start=2,copy=3,process=8,publish=1)
        self.assertEqual(compare(**p,split=False),("bounded-fixture",(((2,14),),12,12)))
        self.assertEqual(compare(**p,split=True),("bounded-fixture",(((2,5),(13,14)),4,3)))
        self.assertEqual(compare(**{**p,"process":0},split=True)[1],(((2,6),),4,4))
        self.assertEqual(compare(**p,split=True,covered=False),("unknown",None))

    def test_merged_and_source(self):
        rows=((2,5,("A",)),(4,7,("A","B")),(7,8,("B",)),(9,10,("A",)))
        self.assertEqual(union_spans(rows,source="A",window=(0,10)),(((2,7),(9,10)),6,5))
        self.assertEqual(union_spans(rows,source="B",window=(0,10)),(((4,8),),4,4))

    def test_stale_snapshot(self):
        self.assertEqual(publish_copy((2,(1,4)),2),("published",5))
        self.assertEqual(publish_copy((2,(1,4)),3),("stale",None))
        with self.assertRaises(ValueError):
            publish_copy((2,[1,4]),2)
        with self.assertRaises(ValueError):
            union_spans(((4,11,("A",)),),source="A",window=(0,10))


if __name__=="__main__":
    unittest.main(verbosity=2)
