"""Offline model. Command data is NEVER executed. Requires Python 3.8+."""
import json
import re
import sys

class Usage(Exception): pass

def handle(args):
    if args == ["version"]:
        return {"schema": 1, "kind": "version", "version": "lab-1"}
    if args == ["list"]:
        return {"schema": 1, "kind": "list", "items": []}
    if not args or args[0] != "plan":
        raise Usage("E_COMMAND")
    if "--" not in args:
        raise Usage("E_SEPARATOR")
    i = args.index("--")
    opts, command = args[1:i], args[i+1:]
    if not command or not command[0]:
        raise Usage("E_COMMAND_DATA")
    fields = {}
    if len(opts) % 2: raise Usage("E_PAIR")
    for key,value in zip(opts[::2], opts[1::2]):
        if key not in ("--name", "--memory-mib"): raise Usage("E_OPTION")
        if key in fields: raise Usage("E_DUPLICATE")
        fields[key] = value
    name = fields.get("--name", "")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,23}", name): raise Usage("E_NAME")
    memory = fields.get("--memory-mib", "128")
    if not re.fullmatch(r"[1-9][0-9]{0,3}", memory) or int(memory) > 4096:
        raise Usage("E_MEMORY")
    return {"schema":1,"kind":"plan","name":name,"memory_mib":int(memory),
            "argv":command,"applied":False}

def main():
    try: result = handle(sys.argv[1:])
    except Usage as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":"), sort_keys=True))
    return 0

if __name__ == "__main__": sys.exit(main())
