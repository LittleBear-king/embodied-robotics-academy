"""Black-box contract test using only the standard library."""
import json, pathlib, subprocess, sys, tempfile
cli = pathlib.Path(__file__).resolve().with_name("model.py")
cases = [
    (["version"], {"kind":"version","version":"lab-1"}),
    (["list"], {"kind":"list","items":[]}),
    (["plan","--name","neck","--","echo","a b",""],{"kind":"plan","name":"neck","memory_mib":128,"argv":["echo","a b",""],"applied":False}),
    (["plan","--memory-mib","4096","--name","x","--","--","--name"],{"memory_mib":4096,"argv":["--","--name"]}),
    ([], "E_COMMAND"), (["run"], "E_COMMAND"), (["list","--name"], "E_COMMAND"),
    (["plan","--name","x"],"E_SEPARATOR"),(["plan","--"],"E_COMMAND_DATA"),
    (["plan","--",""],"E_COMMAND_DATA"),(["plan","--name","--","p"],"E_PAIR"),
    (["plan","--bad","4","--","p"],"E_OPTION"),
    (["plan","--name","x","--name","x","--","p"],"E_DUPLICATE"),
    (["plan","--name","../x","--","p"],"E_NAME"),
    (["plan","--name","x","--memory-mib","4097","--","p"],"E_MEMORY"),
    (["plan","--name","x","--memory-mib","０１","--","p"],"E_MEMORY")]
with tempfile.TemporaryDirectory() as d:
    marker = pathlib.Path(d)/"sentinel"
    marker.write_bytes(b"unchanged")
    def invoke(args):
        p = subprocess.run([sys.executable,"-B",str(cli),*args],cwd=d,capture_output=True,timeout=3)
        return p.returncode,p.stdout,p.stderr
    for args,want in cases:
        first = invoke(args)
        if first != invoke(args): raise RuntimeError(("nondeterministic",args))
        rc,out,err = first
        if isinstance(want,str):
            assert (rc,out,err)==(2,b"",(want+"\n").encode()), (args,first)
        else:
            assert rc==0 and err==b"" and out.endswith(b"\n")
            result=json.loads(out)
            assert result["schema"]==1 and all(result[k]==v for k,v in want.items()), args
        assert list(pathlib.Path(d).iterdir())==[marker] and marker.read_bytes()==b"unchanged"
    a=invoke(["plan","--name","x","--","p"])
    b=invoke(["plan","--memory-mib","128","--name","x","--","p"])
    assert a==b
print(f"PASS {len(cases)} cases (replayed twice); normalized equivalent plans; unchanged sandbox fixture")
