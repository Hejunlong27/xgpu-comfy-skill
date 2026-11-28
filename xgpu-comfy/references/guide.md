# 环境排查与性能参考

## 一、首次接入某台实例时的最小探测（只做一次，别重复）

```bash
uname -a; nvidia-smi; df -h /; free -g
ps aux | grep '[m]ain.py'                       # ComfyUI 是否在跑、用的什么参数
ls /root/ComfyUI; cat /root/ComfyUI/comfyui_version.py
ls /root/miniconda3/envs 2>/dev/null            # conda 环境名
ls /root/ComfyUI/custom_nodes                   # 已装节点
ls /root/ComfyUI/models/{unet,diffusion_models,vae,text_encoders,loras}
```

常见镜像差异点：

| 项 | 说明 |
|---|---|
| ComfyUI 路径 | 多为 `/root/ComfyUI`，也可能是 `/workspace/ComfyUI` |
| Python | 常见 `/root/miniconda3/envs/comfyui/bin/python`；系统 `python` 常不存在，别用裸 `python` |
| 服务进程 | 多为 screen 会话；用 `ps aux \| grep main.py` 抄现有启动参数，重启时照抄 |
| 端口 | 默认 8188；自定义端口看启动参数 |
| Manager | `--enable-manager` 时 `/api/manager/reboot` 未必可用，改节点后 kill + screen 重启最稳 |

## 二、典型故障与处置

| 现象 | 原因 | 处置 |
|---|---|---|
| 上传下载报 `ENOENT`，路径变成 `D:/Program Files/.../root/...` | Git Bash 路径改写 | 命令前置 `MSYS_NO_PATHCONV=1` |
| `screen: command not found` | 非 login shell 的 PATH 不含 `/usr/bin` | 写全 `/usr/bin/screen` |
| 无 `sshpass`，`ssh`/`scp` 无法带密码 | 本机缺依赖 | 一律走 paramiko 执行器 |
| `/object_info/<节点>` 返回 `{}` | 节点未加载 | 看 `/tmp/sd.log` 里的 `IMPORT FAILED`，装依赖后重启 |
| 依赖下载被 CDN 掐流（`SSL unexpected eof`） | 大文件单连接不稳 | `curl -L -C - --retry 8 --retry-all-errors` 套 for 循环续传 |
| 工作流提交报缺节点 | `Reroute` / `MarkdownNote` 等前端虚拟节点 | 转 API 时跳过，它们不需要进 prompt |
| 参考图缺失 | `LoadImage` 指向原平台路径 | 把图传到 `ComfyUI/input/`，改 `widgets_values[0]` 为文件名 |
| 显存 OOM | 分辨率/时长/参考图数量过大 | 降 `megapixels`、缩短 `length`（帧数）、减参考图 |

## 三、性能参考（RTX 4090D 24GB 实测，仅供预估）

| 任务 | 参数 | 耗时 |
|---|---|---|
| MiniMax H3 ref2va | 736×1312 / 124 帧 / 15 步 turbo LoRA / 6 张参考图 | 约 235 秒（≈8.7 s/步），显存峰值 23.8 GB |
| 文本编码器首次加载 | qwen3vl_32b nvfp4 | 60–90 秒，之后走缓存 |

注意：

- Sol-Attn 类稀疏注意力有 `min_tokens` 门槛（常见 12288），短序列会回退 dense，吃不到加速；要见效需拉长时长或提高分辨率。
- int8 量化底模 + `--mmap-torch-files` 可以显著降显存占用，代价是首次加载慢。
- 云端按小时计费，调试阶段先用小分辨率短时长跑通链路，再放大。

## 四、常用 API 速查

| 用途 | 请求 |
|---|---|
| 全量节点定义 | `GET /object_info` |
| 单节点定义 | `GET /object_info/<节点名>` |
| 提交任务 | `POST /prompt`，body `{"prompt": {...}, "client_id": "..."}` |
| 队列状态 | `GET /queue` |
| 任务结果 | `GET /history/<prompt_id>`（`{}` = 未完成） |
| 中断 | `POST /interrupt` |
| 清空队列 | `POST /queue`，body `{"clear": true}` |
| 系统状态 | `GET /system_stats` |
