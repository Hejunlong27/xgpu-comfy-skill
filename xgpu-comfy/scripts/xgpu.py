#!/usr/bin/env python3
"""仙宫云 / 任意 GPU 云主机 SSH 执行器（paramiko）。

用法:
    python xgpu.py "命令"                 # 执行远程命令
    python xgpu.py --put 本地 远端         # SFTP 上传
    python xgpu.py --get 远端 本地         # SFTP 下载
    python xgpu.py --batch 命令清单.txt    # 一次连接内执行多条（省握手）
    python xgpu.py --check                # 只验证连通性并打印环境摘要
    python xgpu.py --init                 # 生成配置模板到 ~/.xgpu/xgpu.env

配置查找顺序：
    1. 环境变量 XGPU_HOST / XGPU_PORT / XGPU_USER / XGPU_PASS / XGPU_KEY
    2. ~/.xgpu/xgpu.env（KEY=VALUE 逐行）
    3. 脚本同级目录的 xgpu.env

密钥优先：若 XGPU_KEY 指向的私钥存在则走密钥，认证失败自动回退密码。

⚠️ Windows Git Bash 下远端路径参数会被 MSYS 改写，命令前加 MSYS_NO_PATHCONV=1
"""
import os
import sys
import pathlib

try:
    import paramiko
except ImportError:
    print("缺少依赖：pip install paramiko")
    sys.exit(2)

HOME = pathlib.Path.home()
CONF_CANDIDATES = [HOME / ".xgpu" / "xgpu.env",
                   pathlib.Path(__file__).resolve().parent / "xgpu.env"]

TEMPLATE = """# 仙宫云实例连接信息（从控制台的 SSH 连接弹窗里抄）
XGPU_HOST=你的实例地址.ssh.x-gpu.com
XGPU_PORT=你的端口
XGPU_USER=root
XGPU_PASS=你的实例密码
# 可选：免密私钥路径
# XGPU_KEY=~/.ssh/id_ed25519
"""


def load_conf():
    cfg = {}
    for p in CONF_CANDIDATES:
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip().strip('"').strip("'")
            break
    for k in ("HOST", "PORT", "USER", "PASS", "KEY"):
        env = os.environ.get("XGPU_" + k)
        if env:
            cfg["XGPU_" + k] = env
    return cfg


def connect(cfg):
    host = cfg.get("XGPU_HOST", "")
    if not host:
        print("未配置实例地址。运行 `python xgpu.py --init` 生成 "
              f"{CONF_CANDIDATES[0]} 后填写，或设置环境变量 XGPU_HOST 等。")
        sys.exit(2)
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    key = cfg.get("XGPU_KEY")
    key_path = pathlib.Path(os.path.expanduser(key)) if key else None
    if key_path and key_path.exists():
        try:
            c.connect(host, port=int(cfg.get("XGPU_PORT", 22)),
                      username=cfg.get("XGPU_USER", "root"),
                      key_filename=str(key_path),
                      timeout=20, banner_timeout=30, auth_timeout=30)
            return c
        except paramiko.AuthenticationException:
            pass
    c.connect(host, port=int(cfg.get("XGPU_PORT", 22)),
              username=cfg.get("XGPU_USER", "root"),
              password=cfg.get("XGPU_PASS", ""),
              timeout=20, banner_timeout=30, auth_timeout=30)
    return c


def run(c, cmd, timeout=600):
    _, out, err = c.exec_command(cmd, timeout=timeout)
    o = out.read().decode("utf-8", "replace")
    e = err.read().decode("utf-8", "replace")
    code = out.channel.recv_exit_status()
    sys.stdout.write(o)
    if e.strip():
        sys.stderr.write("\n[stderr]\n" + e)
    return code


CHECK = r"""
echo "host: $(hostname)  os: $(. /etc/os-release 2>/dev/null; echo $PRETTY_NAME)"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader 2>/dev/null || echo "GPU: 未检测到 nvidia-smi"
free -g | awk 'NR==2{printf "mem: %sG total / %sG free\n",$2,$4}'
df -h / | awk 'NR==2{printf "disk: %s total / %s avail\n",$2,$4}'
curl -s -o /dev/null -w "comfyui:%{http_code}\n" http://127.0.0.1:8188/system_stats 2>/dev/null || echo "comfyui:不可达"
"""


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    if args[0] == "--init":
        p = CONF_CANDIDATES[0]
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            print(f"已存在：{p}")
        else:
            p.write_text(TEMPLATE, encoding="utf-8")
            print(f"已生成配置模板：{p}\n请填入实例信息后重试。")
        return 0

    cfg = load_conf()
    c = connect(cfg)
    try:
        if args[0] == "--check":
            return run(c, CHECK)
        if args[0] == "--put":
            sftp = c.open_sftp()
            sftp.put(args[1], args[2])
            sftp.close()
            print(f"uploaded {args[1]} -> {args[2]}")
            return 0
        if args[0] == "--get":
            sftp = c.open_sftp()
            sftp.get(args[1], args[2])
            sftp.close()
            print(f"downloaded {args[1]} -> {args[2]}")
            return 0
        if args[0] == "--batch":
            rc = 0
            for line in pathlib.Path(args[1]).read_text(encoding="utf-8").splitlines():
                cmd = line.rstrip("\n")
                if not cmd.strip() or cmd.strip().startswith("#"):
                    continue
                print(f"\n>>> {cmd}")
                rc = run(c, cmd)
            return rc
        return run(c, " ".join(args))
    finally:
        c.close()


if __name__ == "__main__":
    sys.exit(main())
