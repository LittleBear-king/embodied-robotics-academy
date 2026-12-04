"""Purely in-memory fictional permissions lifecycle; no hardware or real credentials."""
class Rules:
    EDGES = {
        ("factory", "staged"): ("quality", {"calibration", "trace"}),
        ("staged", "user"): ("release", {"approval", "factory_revoked"}),
        ("user", "service"): ("service_desk", {"case", "scope"}),
        ("service", "staged"): ("quality", {"retest", "service_revoked"}),
        ("user", "retired"): ("asset_owner", {"retirement"}),
    }
    PERMS = {
        "factory": {"identity_read", "calibration_write"},
        "staged": {"identity_read"},
        "user": {"identity_read", "normal_operation"},
        "service": {"identity_read", "scoped_diagnostics"},
        "retired": set(),
    }

def step(state, target, actor, evidence):
    row=Rules.EDGES.get((state,target))
    if row is None: return state,"NO_EDGE"
    role,required=row
    if role!=actor: return state,"WRONG_ROLE"
    if not required<=set(evidence): return state,"MISSING_EVIDENCE"
    return target,"TRANSITION"

if __name__=="__main__":
    tests=[
      ("factory","staged","operator",{"calibration","trace"},"WRONG_ROLE"),
      ("factory","user","release",{"approval","factory_revoked"},"NO_EDGE"),
      ("factory","staged","quality",{"calibration"},"MISSING_EVIDENCE"),
      ("factory","staged","quality",{"calibration","trace"},"TRANSITION"),
      ("staged","user","release",{"approval"},"MISSING_EVIDENCE"),
      ("staged","user","release",{"approval","factory_revoked"},"TRANSITION"),
      ("user","service","service_desk",{"case","scope"},"TRANSITION"),
      ("service","staged","quality",{"retest"},"MISSING_EVIDENCE"),
      ("service","staged","quality",{"retest","service_revoked"},"TRANSITION"),
      ("user","retired","asset_owner",{"retirement"},"TRANSITION"),
      ("retired","factory","quality",{"calibration","trace"},"NO_EDGE")]
    for a,b,r,e,want in tests:
        got=step(a,b,r,e)
        assert got==((b if want=="TRANSITION" else a),want)
        print(a,b,want)
    assert "calibration_write" not in Rules.PERMS["user"]
    assert "normal_operation" not in Rules.PERMS["service"]
