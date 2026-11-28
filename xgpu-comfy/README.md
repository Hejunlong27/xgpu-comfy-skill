# xgpu-comfy

在仙宫云（x-gpu）等 GPU 云主机上远程运行 ComfyUI 的 Skill。

## 能做什么

- 开箱引导：没有账号/镜像时引导注册开通，有则直接进入配置
- SSH 连接封装：命令行执行、文件上传下载、批量命令（paramiko，免装 sshpass）
- ComfyUI 全链路：取节点定义 → UI 工作流转 API 格式 → 提交任务 → 轮询 → 取回成片
- 服务运维：重启/拉起 ComfyUI、装单文件自定义节点、看加载日志
- 故障处置：路径改写、screen 缺失、CDN 断流、节点未加载、显存不足

## 安装

把本目录放到 skills 目录下（或通过 SkillHub 一键安装），确保结构为：

```
xgpu-comfy/
├── SKILL.md
├── scripts/
│   ├── xgpu.py
│   └── ui2api.py
└── references/
    └── guide.md
```

依赖：Python 3.8+、`paramiko`（`pip install paramiko`）。

## 快速开始

```bash
python scripts/xgpu.py --init     # 生成 ~/.xgpu/xgpu.env，填入实例地址/端口/账号/密码
python scripts/xgpu.py --check    # 验证连通性，打印 GPU/磁盘/ComfyUI 状态
python scripts/xgpu.py "nvidia-smi"
python scripts/xgpu.py --put 本地文件 /root/目标路径
python scripts/xgpu.py --get /root/ComfyUI/output/xxx.mp4 ./xxx.mp4
```

Windows Git Bash 下远端路径参数需前置 `MSYS_NO_PATHCONV=1`。

## 版本

- 1.1.1 — 补 MIT 许可证；标注适用边界与安装依赖
- 1.1.0 — 增加开箱引导流程与 `--check`/`--init`；配置与凭据分离（`~/.xgpu/xgpu.env` + 环境变量覆盖）；补充故障处置与性能参考

## 许可

MIT License，见 `LICENSE`。
