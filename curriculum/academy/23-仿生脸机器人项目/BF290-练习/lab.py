"""Synthetic serial-number traceability; fixed in-memory rows only."""
import argparse,csv
from pathlib import Path

# kind, record id, finished unit, generation, anchor
BASE=(
 ("product","P-A","P-A",2,"CONFIG-2"),
 ("installation","INSTALL-2","P-A",2,"CONFIG-2"),
 ("skin","BATCH-2","P-A",2,"INSTALL-2"),
 ("firmware","IMAGE-2","P-A",2,"CONFIG-2"),
 ("calibration","CAL-2","P-A",2,"CONFIG-2"),
 ("service","REB-1","P-A",2,"CONFIG-2"),
 ("test","PASS-2","P-A",2,"REB-1"),
 ("firmware","IMAGE-1","P-A",1,"CONFIG-1"),
 ("test","PASS-1","P-A",1,"CONFIG-1"),
 ("skin","BATCH-OTHER","P-B",2,"INSTALL-2"),
)
def change(kind,field,value):
 old=next(x for x in BASE if x[0]==kind)
 new=list(old); new[field]=value
 return tuple(tuple(new) if x==old else x for x in BASE)
def drop(key): return tuple(r for r in BASE if r[1]!=key)
DATA=(
 ("complete",BASE,"trace_complete"),
 ("no_batch",drop("BATCH-2"),"skin_scope_mismatch"),
 ("missing_install",drop("INSTALL-2"),"installation_missing"),
 ("no_cal",drop("CAL-2"),"calibration_missing"),
 ("prior_fw_only",drop("IMAGE-2"),"firmware_scope_mismatch"),
 ("wrong_cal_base",change("calibration",4,"CONFIG-1"),"calibration_wrong_anchor"),
 ("no_service",drop("REB-1"),"service_missing"),
 ("historic_test_only",drop("PASS-2"),"test_scope_mismatch"),
 ("test_wrong_anchor",change("test",4,"CONFIG-2"),"test_wrong_anchor"),
 ("duplicate_skin",BASE+(("skin","BATCH-DUP","P-A",2,"INSTALL-2"),),"skin_ambiguous"),
 ("wrong_product_scope",change("product",2,"P-B"),"product_scope_mismatch"),
 ("duplicate_record",BASE+(BASE[2],),"skin_ambiguous"),
)
def trace(rows):
 def one(kind,anchor):
  available=[r for r in rows if r[0]==kind]
  scoped=[r for r in available if r[2:4]==("P-A",2)]
  found=[r for r in scoped if r[4]==anchor]
  if not available: return kind+"_missing",None
  if not scoped: return kind+"_scope_mismatch",None
  if not found: return kind+"_wrong_anchor",None
  if len(found)!=1: return kind+"_ambiguous",None
  return "",found[0][1]
 picks={}
 for kind,anchor in (("product","CONFIG-2"),("installation","CONFIG-2"),("skin","installation"),
                     ("firmware","CONFIG-2"),("calibration","CONFIG-2"),("service","CONFIG-2"),
                     ("test","service")):
  status,key=one(kind,picks.get(anchor,anchor))
  if status: return status,tuple(picks.values())
  picks[kind]=key
 return "trace_complete",tuple(picks.values())
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
 decisions,ledger=[],[]
 for case,rows,exp in DATA:
  status,picks=trace(rows)
  if status!=exp or trace(tuple(reversed(rows)))!=(status,picks): raise RuntimeError(case)
  decisions.append((case,status,";".join(picks),"yes" if {r[0] for r in rows}>={"skin","firmware","calibration","service","test"} else "no"))
  ledger.extend((case,*r) for r in rows)
 if out:
  out.mkdir()
  for name,h,rows in (
    ("ledger.csv","case,kind,record,unit,generation,anchor",ledger),
    ("decisions.csv","case,status,chain,blind_categories_present",decisions)):
   with (out/name).open("x",encoding="utf-8",newline="") as f:
    w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(rows)
 print(f"{len(decisions)} paper cases; {len(ledger)} trace rows; ordered/reverse checks passed")
if __name__=="__main__": main()
