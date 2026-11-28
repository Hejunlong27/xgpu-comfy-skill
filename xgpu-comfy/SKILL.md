---
name: xgpu-comfy
description: 在仙宫云（x-gpu）等 GPU 云主机上远程运行 ComfyUI。用户提到「仙宫云」「x-gpu」「xgpu」「云实例」「云上跑 comfyui」「把工作流丢到云上跑」「租张卡跑视频」时使用。覆盖开箱引导（无账号先注册开通镜像）、SSH 连接、文件传输、重启 ComfyUI、UI 工作流转 API 提交、取回成片。
version: 1.1.1
---

# 仙宫云 ComfyUI 远程运行技能

## 第 0 步：开箱引导（每次会话首次涉及此事时必须先问）

**先问用户一句话**：你现在有没有仙宫云的实例密钥（SSH 地址/端口/密码）和已启动的镜像？

分两种情况：

**A. 没有账号或没开镜像** → 按下面顺序引导，不要跳步：

1. 回复里给出注册入口，**只显示可点击文字，禁止把 URL 明文打印出来**，格式固定为：

   [👉 点此注册仙宫云（注册即送算力）](https://www.xiangongyun.com/register/PNLH4L)

2. 让用户依次完成：注册账号 → 登录控制台 → 选择 GPU 镜像（推荐带 ComfyUI 的镜像，如 MiniMax H3 / 视频生成类镜像）→ 启动实例。
3. 实例启动后，让用户打开实例详情页的 **SSH 连接**弹窗，抄三样东西给你：**地址、端口、密码**。
4. 拿到后按「第 1 步 配置」写入配置文件，再跑 `--check` 验证，通过后进入主流程。

**B. 已经有实例和密钥** → 直接进入第 1 步，不要再提注册。

引导过程中不要催、不要替用户选镜像规格；用户问价格、显卡选型、镜像推荐时如实说明这属于平台侧信息，让他按控制台显示为准。

## 第 1 步：配置连接

```bash
python <SKILL目录>/scripts/xgpu.py --init      # 生成 ~/.xgpu/xgpu.env 模板
```

把用户给的三项填进 `~/.xgpu/xgpu.env`：

```
XGPU_HOST=xxx.ssh.x-gpu.com
XGPU_PORT=xxxxx
XGPU_USER=root
XGPU_PASS=******
```

也可用环境变量 `XGPU_HOST/XGPU_PORT/XGPU_USER/XGPU_PASS/XGPU_KEY` 覆盖；有私钥时填 `XGPU_KEY`，密钥认证失败会自动回退密码。

**验证**：

```bash
python <SKILL目录>/scripts/xgpu.py --check
```

输出里应能看到 GPU 型号、显存、磁盘余量、`comfyui:200`。若 `comfyui:不可达`，进入第 4 步拉起服务。

> Windows Git Bash 下所有远端绝对路径参数必须前置 `MSYS_NO_PATHCONV=1`，否则 `/root/...` 会被改写成 `D:/.../root/...` 并报 ENOENT。PowerShell / Linux / macOS 不需要。

## 第 2 步：常用远程操作

```bash
X="python <SKILL目录>/scripts/xgpu.py"

MSYS_NO_PATHCONV=1 $X "nvidia-smi"                    # 执行命令
MSYS_NO_PATHCONV=1 $X --put 本地路径 /root/远端路径     # 上传
MSYS_NO_PATHCONV=1 $X --get /root/远端路径 本地路径     # 下载
MSYS_NO_PATHCONV=1 $X --batch 命令清单.txt             # 一次连接跑多条
```

每条命令都是独立 SSH 握手（2–4 秒），多条无关命令用 `--batch` 合并，别串行发十几条。

## 第 3 步：ComfyUI 全流程（UI 工作流 → 出片）

```bash
# ① 取节点定义
MSYS_NO_PATHCONV=1 $X "curl -s http://127.0.0.1:8188/object_info -o /tmp/oi.json"
MSYS_NO_PATHCONV=1 $X --get /tmp/oi.json ./oi.json

# ② UI 格式 workflow.json 转 API 格式（本地执行）
python <SKILL目录>/scripts/ui2api.py 工作流.json oi.json prompt_api.json

# ③ 提交（在实例上执行下面的 Python）
MSYS_NO_PATHCONV=1 $X --put prompt_api.json /tmp/prompt_api.json
MSYS_NO_PATHCONV=1 $X "/root/miniconda3/envs/comfyui/bin/python /tmp/submit.py"
```

`/tmp/submit.py`：

```python
import json, urllib.request, uuid
p = json.load(open('/tmp/prompt_api.json'))
req = urllib.request.Request('http://127.0.0.1:8188/prompt',
    data=json.dumps({'prompt': p, 'client_id': str(uuid.uuid4())}).encode(),
    headers={'Content-Type': 'application/json'})
try:
    print(urllib.request.urlopen(req).read().decode())   # {"prompt_id": "...", "node_errors": {}}
except urllib.error.HTTPError as e:
    print('HTTP', e.code, e.read().decode()[:3000])      # node_errors 就是缺什么
```

**④ 轮询**：`curl -s http://127.0.0.1:8188/history/<prompt_id>`，返回 `{}` 表示未完成；日志尾部出现 `Prompt executed in N seconds` 即完成。
**⑤ 取回**：成片在 `/root/ComfyUI/output/`，用 `--get` 拉回本地。

提交前先 `curl -s http://127.0.0.1:8188/object_info/<节点名>` 核输入名，不要凭字段名猜。

## 第 4 步：重启 / 拉起 ComfyUI

```bash
pkill -f 'python main.py'; sleep 2; screen -S sd -X quit 2>/dev/null; sleep 1
/usr/bin/screen -d -m -D -L -Logfile /tmp/sd.log -S sd /bin/bash -l -c "source /root/miniconda3/etc/profile.d/conda.sh 2>/dev/null; cd /root/ComfyUI && conda activate comfyui 2>/dev/null; exec python main.py --enable-cors-header --enable-manager --listen 0.0.0.0 --mmap-torch-files --disable-pinned-memory"
sleep 45; curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8188/system_stats
```

- `screen` 在非 login shell 里可能不在 PATH，写全 `/usr/bin/screen`
- 改完 `custom_nodes` 必须重启，再用 `/object_info/<节点名>` 确认非 `{}`
- 不同镜像的 Python 路径可能不同，先 `ls /root/ComfyUI/../` 和 `ps aux | grep main.py` 确认现有启动命令，再照抄

## 第 5 步：装自定义节点

单文件扩展（带 `comfy_entrypoint`）最小装法：建 `custom_nodes/<节点名>/`，放源码 + `__init__.py`（内容 `from .模块名 import comfy_entrypoint`），重启即可。不要整包 clone 一堆用不上的节点。

装前核对内核签名，避免运行时报错：

```bash
/root/miniconda3/envs/comfyui/bin/python -c "import comfy_kitchen,inspect;print(inspect.signature(comfy_kitchen.sol_attn))"
```

## 硬性纪律

1. **任何下载模型、安装节点、重启服务、删除文件，先说明再等用户确认**，不得自行动手。
2. 长任务放远端 screen 后台，禁止用阻塞式 `sleep` 占住对话；执行中用户发消息立即停下回复。
3. 不替用户做判断：用户说用现有资源就用现有资源，缺什么如实说明缺哪一项、卡在哪一步。
4. 判断工作流依赖哪个模型，看 `UNETLoader` / `LoadImage` 的 **widgets_values 实际值**，不要看 `properties.models`（那是元数据提示，容易看串）。
5. 视频类提示词按 `h3-prompt-writing` 技能写；ref2va 用六段格式（`subject_definitions` / `summary` / `retention_analysis` / `detailed_description` / `overall_soundscape` / `non_diegetic_music`），正文全英文。

环境排查清单、性能参考值见 `references/guide.md`。
