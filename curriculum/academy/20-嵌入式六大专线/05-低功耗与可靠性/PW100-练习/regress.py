from hashlib import sha256
from pathlib import Path
import subprocess
import sys

ANCHORED = (
    ("PW097-练习/missing.py", "4f06888c3dcbbd61be6798a069e81f3fbdfa72f7438830cef31efa50ecc4c852"),
    ("PW098-练习/review.py", "906a722ba5c639387a4ae54a63d66d8da7c679fcc91a374f0f7ed2b488c594ae"),
    ("PW099-练习/gate.py", "4b9cb2bd4d19dcaa191b19193253eaacd09f3de272c25d8995256e8ea3169c1b"),
)

def main():
    if len(sys.argv) != 2:
        raise SystemExit("传入以前已验收的三份离线练习所在路线目录")
    directory = Path(sys.argv[1])
    # 固定三条路径，不遍历目录；读一次，校验的字节即子进程执行的字节。
    copies = tuple((name, (directory/name).read_bytes(), digest) for name,digest in ANCHORED)
    for name,data,digest in copies:
        if sha256(data).hexdigest() != digest:
            raise SystemExit(f"摘要不匹配，未运行任何上游练习：{name}")
    for name,data,digest in copies:
        outputs = [subprocess.run([sys.executable, flags, "-"],input=data,
                   capture_output=True,check=True).stdout for flags in ("-IB","-IOB")]
        if outputs[0] != outputs[1] or not outputs[0].strip():
            raise SystemExit(f"独立模式输出不一致或为空：{name}")
        print(name, "摘要匹配，两种模式一致")
        print(outputs[0].decode("utf-8"),end="")

if __name__ == "__main__":
    main()
