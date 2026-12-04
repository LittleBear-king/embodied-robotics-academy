"""Synthetic interval, budget and calibration decision; not a board interface."""
def evaluate(idle_ms, keep_mw, off_mw, transition_ms, transition_uj,
             calibration_ms, calibration_uj, result_ms, max_resume_ms, good):
    items=(idle_ms,keep_mw,off_mw,transition_ms,transition_uj,
           calibration_ms,calibration_uj,result_ms,max_resume_ms)
    if any(type(x) is not int or x<0 for x in items) or not idle_ms or type(good) is not bool:
        raise ValueError("invalid synthetic data")
    hold=idle_ms-transition_ms-calibration_ms
    if hold<0: return "TOO_SHORT",None
    delta=keep_mw*idle_ms-(transition_uj+calibration_uj+off_mw*hold)
    if result_ms>max_resume_ms:return "LATE",delta
    if not good:return "UNVERIFIED",delta
    return ("SAVE" if delta>0 else "NO_SAVING"),delta
if __name__=="__main__":
    def row(w,r=14,limit=15,g=True):
        return evaluate(w,5,1,5,25,7,35,r,limit,g)
    for x,want in [(row(8),("TOO_SHORT",None)),(row(12),("NO_SAVING",0)),
                   (row(30),("SAVE",72)),(row(30,g=False),("UNVERIFIED",72)),
                   (row(30,16),("LATE",72))]:
        assert x==want
        print(x)
    for bad in [(0,5,1,5,25,7,35,14,15,True),
                (30,5,1,5,25,7,-1,14,15,True),
                (30,5,1,5,25,7,35,14,15,1)]:
        try: evaluate(*bad)
        except ValueError: pass
        else: raise AssertionError("invalid data")
