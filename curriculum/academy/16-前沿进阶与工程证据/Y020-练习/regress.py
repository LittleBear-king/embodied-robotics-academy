from hashlib import sha256
from pathlib import Path
import subprocess
import sys

ANCHORS=(
 ("Y011-练习/frames.py","f8a8f8dceb60ce32e19b4f80f381a06da62220e18ea7ee8830aab7a0cf12b292"),
 ("Y013-练习/increments.py","32922e4f9a3b292e7016378998af324f448d8c591bd93460202e01877ad4e994"),
 ("Y017-练习/gap.py","fbe5e57bfc3a5e770da82fcfeaa320f145d770fe83a30c225145bfb2a427f021"),
 ("Y019-练习/coordinates.py","b0773643e89e4eedbc7d1810260866d4c85cff7fb069f43864b910111432dc82"),
)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("提供先前已验收合成附件所在的路线目录")
    root=Path(sys.argv[1])
    copies=tuple((name,(root/name).read_bytes(),expect) for name,expect in ANCHORS)
    for name,content,expect in copies:
        if sha256(content).hexdigest()!=expect:
            raise SystemExit(f"摘要不匹配，不运行任一上游附件：{name}")
    for name,content,_ in copies:
        out=[subprocess.run([sys.executable,m,"-"],input=content,capture_output=True,check=True).stdout
             for m in ("-IB","-IOB")]
        if out[0]!=out[1] or not out[0].strip():
            raise SystemExit(f"输出不一致或为空：{name}")
        print(name,"摘要匹配、双模式一致")
        print(out[0].decode(),end="")

if __name__=="__main__":
    main()
