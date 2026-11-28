# xgpu-comfy

在仙宫云（x-gpu）等 GPU 云主机上远程运行 ComfyUI 的 Skill 包。

面向需要在云端 GPU 上跑 ComfyUI 工作流、但不想手工搭环境的用户：
封装了开箱引导、SSH 连接、文件传输、服务重启、UI 工作流转 API 提交、成片取回的全链路。

## 目录

```
xgpu-comfy/
├── SKILL.md              技能主文件：开箱引导 + 6 步流程 + 硬性纪律
├── README.md             安装与快速开始
├── LICENSE               MIT 许可证
├── scripts/
│   ├── xgpu.py           SSH 执行器（paramiko）：命令/上传/下载/批量/体检/初始化
│   └── ui2api.py         ComfyUI UI 工作流 → API prompt 转换
└── references/
    └── guide.md          环境探测清单、故障处置、性能参考、API 速查
```

## 安装

把 `xgpu-comfy/` 整个目录放进 skills 目录，或通过 SkillHub 安装。

依赖：Python 3.8+、`paramiko`。

## 快速开始

```bash
cd xgpu-comfy
pip install paramiko

python scripts/xgpu.py --init     # 生成 ~/.xgpu/xgpu.env
# 填入实例的地址 / 端口 / 账号 / 密码

python scripts/xgpu.py --check    # 体检：GPU、内存、磁盘、ComfyUI 状态
python scripts/xgpu.py "nvidia-smi"
python scripts/xgpu.py --put 本地文件 /root/目标路径
python scripts/xgpu.py --get /root/ComfyUI/output/xxx.mp4 ./xxx.mp4
```

Windows Git Bash 下远端路径参数需前置 `MSYS_NO_PATHCONV=1`（SKILL.md 内有说明）。

## 适用与边界

- 适用：任意可通过 SSH 访问的 GPU 云主机上的 ComfyUI（默认路径 `/root/ComfyUI`、端口 8188）
- 适用：需要脚本化提交工作流、批量出片、自动化回归的场景
- 不适用：平台控制台操作（开机、关机、计费、换镜像）——这些仍需在平台侧完成

## 无账号？

仙宫云注册入口见 SKILL.md 第 0 步。

## 许可

MIT License，见 [LICENSE](LICENSE)。
