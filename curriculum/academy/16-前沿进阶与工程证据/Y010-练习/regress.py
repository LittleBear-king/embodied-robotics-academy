from hashlib import sha256
from pathlib import Path
import subprocess
import sys

ANCHORS=(
 ("Y003-练习/clock.py","bfa503c54d797ac50298015180cae181e842dbfa7179c7722d75bb2994e64125"),
 ("Y006-练习/interpolate.py","7553fb6efaa461e1d9ed9e159211f409917c930a706ef1ee4e8baa153ffebea8"),
 ("Y008-练习/window.py","23b7480be325f22af2a069942b5e9b9ff9469bee379e94bcabdbb0b377d187b8"),
 ("Y009-练习/mask.py","0a45b1813486fd73466aff2f644360a1d644617123548037f44d6cd3885490ce"),
)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("参数只能指定四项已验收练习所在的课程目录")
    directory=Path(sys.argv[1])
    items=[(name, (directory/name).read_bytes(), expected) for name,expected in ANCHORS]
    for name,blob,expected in items:
        if sha256(blob).hexdigest()!=expected:
            raise SystemExit(f"摘要不匹配，未运行任何上游练习：{name}")
    for name,blob,expected in items:
        outputs=[subprocess.run([sys.executable,mode,"-"],input=blob,
                 capture_output=True,check=True).stdout for mode in ("-IB","-IOB")]
        if outputs[0]!=outputs[1] or not outputs[0].strip():
            raise SystemExit(f"两模式不一致或无输出：{name}")
        print(name, "摘要匹配、双模式一致")
        print(outputs[0].decode(),end="")

if __name__ == "__main__":
    main()
