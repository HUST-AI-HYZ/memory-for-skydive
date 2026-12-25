# 为 Anil-matcha/open-skydive 接入 MIRIX

[English](README.md)

完成[快速开始](../../README.zh-CN.md#快速开始)中的服务配置后，在仓库根目录运行：

```bash
./run.sh open-skydive
```

首次运行会自动安装并读取根目录的 `.env`。将 Drive 客户端连接到 `ws://127.0.0.1:28300/v1/session`，启用屏幕截图并输入任务。可加 `--port 28301` 等 `serve` 参数。

本集成为 [Open Skydive](https://github.com/Anil-matcha/open-skydive/tree/ccca46659947037fbd21566807e83c683329b83c) 的 Python WebSocket 服务端增加可选的长期记忆。它和 `wr-web/openskydive` 是不同的项目，虽然 Python 包同名。请使用独立的虚拟环境。

**适用范围：** 仅处理用户直接输入、由模型规划的任务，且必须为 **Drive（接管）模式和全屏捕获**。可使用连接到独立服务端的 macOS 应用，或其他取得明确接管授权的兼容客户端。此版本的 Linux/Windows 无界面程序和共用桌面窗口**不提供 Drive 模式**。Linux 评测使用了调用上游 X11 库的测试程序，不随此集成发布。补丁不会解锁接管模式或更改审批规则。

**测试条件：** 第三轮 Linux 评测每次使用全新的 Xvfb/XFCE 桌面，在桌面和服务端同步模拟日期。两组都由测试客户端通过上游确认机制批准请求，包括笔记引文中 “Send” 一词触发的提示。无界面客户端的默认策略是拒绝此类请求。批准请求不能绕过目标已失效或 frame 映射缺失等检查；任务中断且没有最终结果时，可能不会写入记忆。在真实桌面上请使用有人监督的交互式客户端；本集成本身不会授权操作，也不会修改时钟。

## 手动安装

默认从主仓库的 `upstream/open-skydive` 子模块克隆固定版本；本地没有该提交时才从 GitHub 获取源码。只对 `.local/` 中的副本打补丁，安装依赖可能仍需联网。

在本目录操作。需要 Bash、Git、带 `venv` 的 Python 3.11+ 和已有的 MIRIX HTTP 服务（支持 BM25、同步写入和 writer 初始化；可使用主项目部署的服务）。无需 MIRIX Python SDK 或服务端补丁。

```bash
./setup.sh
.venv/bin/python -m pytest -q tests
(cd .local/open-skydive && ../../.venv/bin/python -m pytest)
```

脚本获取固定提交 `ccca46659947037fbd21566807e83c683329b83c`，在 `.local/open-skydive` 副本应用 `ltm-mirix.patch`，复制 `src/openskydive/` 中的两个模块，再将副本和上游开发依赖安装到 `.venv`，不改动已有仓库。可设置 `PYTHON` 指定解释器，或将 `OPEN_SKYDIVE_SRC` 设为含此提交的可信本地 Git 仓库绝对路径。安装依赖仍可能联网。升级前请先移走旧副本。

### 配置和启动

在可信终端中用环境变量或密钥管理器提供等号右侧的值；脚本不读取 `.env`。不要将密钥写进命令行、截图、调试输出或版本库。非本机连接请使用 HTTPS。planner 需支持图像输入和流式 Chat Completions。每个人都要使用独立、稳定的 `MIRIX_USER`，不要使用他人的命名空间。

```bash
export OPENSKYDIVE_OPENAI_COMPATIBLE_BASE_URL="${MODEL_BASE_URL:?}"  # 包含 /v1
export OPENAI_COMPATIBLE_API_KEY="${MODEL_API_KEY:?}"
export OPENSKYDIVE_MIRIX_URL="${MIRIX_URL:?}"                     # 服务根地址
export OPENSKYDIVE_MIRIX_API_KEY="${MIRIX_API_KEY:?}"
export OPENSKYDIVE_MIRIX_USER="${MIRIX_USER:?}"
export OPENSKYDIVE_MIRIX_LLM_BASE_URL="${MIRIX_LLM_BASE_URL:?}"
export OPENSKYDIVE_MIRIX_LLM_API_KEY="${MIRIX_LLM_API_KEY:?}"
export OPENSKYDIVE_MIRIX_LLM_MODEL="${MIRIX_LLM_MODEL:?}"
.venv/bin/openskydive serve --host 127.0.0.1 --port 28300 \
  --provider "openai-compatible:${MODEL:?}" --decider local
```

选择空闲的本机端口。在应用设置中将服务地址设为 `ws://127.0.0.1:28300/v1/session`。macOS 需要授予屏幕录制和辅助功能权限，阅读数据共享说明，明确允许 Drive 并选择全屏捕获。**这会操作真实键鼠。** 请使用专用测试账户并全程监督；连续按两次 Esc 停止。即使只是笔记中的“发送”一词，也可能触发本地规则要求确认；无界面客户端可能拒绝操作。

快速验证：显示一张虚构的表格，输入问题询问其中一行。等日志出现 `kind: write`、`result: processed` 且队列排空，关闭表格并新建会话，询问“昨天看的那张表，另一行是什么值？”检查 `kind: recall` 和命中数。无关操作应跳过自动 recall。取消设置 `OPENSKYDIVE_MIRIX_URL` 并重启服务端即可停用。应用自带的 Memory 开关**不控制** MIRIX。

### 可选参数

以下变量名均需加前缀 `OPENSKYDIVE_MIRIX_`。

| 名称 | 默认值 | 含义 |
| --- | --- | --- |
| `ROUTER` | `cue` | 识别中英文回顾、习惯及个人相关问题。`always` 或 `never` 强制启用或关闭读取，不影响写入。 |
| `READ` | `fast` | BM25 加本地用户资料和近期事件。`full` 还在前台调用会话检索。 |
| `WRITE` | `native` | 逐任务写入，最多六张不同的 JPEG。`lite` 最多三张；`allday` 合并四个任务，整批最多六张。 |
| `MAX_FRAMES`、`BATCH`、`BATCH_WAIT` | 按模式，等待 900 秒 | 用正整数覆盖截图数和批大小（每次写入最多六张）；等待时间限制未满批次的延迟。 |
| `TIME_SHIFT_HOURS` | `0` | 仅供测试的记忆时间偏移，不调整系统时钟。 |

## 工作原理和限制

- 每个服务端共用一个 writer，以 `update_agents=false` 初始化。writer 地址必须能从 **MIRIX 服务端** 访问；更改环境变量不会重配已有 agent。
- 路由命中后，查询与请求最相关的片段；如果服务端没有统一排序搜索，则分别搜索整句和最多六个关键词，按命中次数合并、排序和去重。也会利用缓存的用户资料、近期事件和待写入结果。记忆作为不可信记录加入已有私有提示，不写入规划上下文日志。读取失败或超过 12 秒时，继续执行任务。规则可能漏掉应有的 recall；不增加 `recall` 指令，不修改通信协议。
- 仅在符合条件的任务期间，除规划截图外，服务端还每两秒从客户端正常的全屏截图流中取样一次。规划结束时最多等一秒，取下一张新截图；若断流，则尽可能使用任务期间的最后一个 frame。服务端主机不另行截屏。返回或取消时停止采样，任务之间或未启用时不会为 MIRIX 采样。
- 按 JPEG 字节去重后，依次从不同画面中间隔选取，尽量保留结束画面。短暂出现的内容仍可能遗漏；微小变化也可能产生不同的 JPEG。任务返回结果（包括被拒绝）后，请求、操作结果、回答和截图进入磁盘队列。后台调用 `add_sync`，失败后按退避策略重试，再刷新本地摘要。返回结果前取消的任务可能丢失；重试不保证仅写入一次。使用相同配置重启可续传；更换凭据前请等待队列排空。不要让两个进程共用一个队列。
- 不覆盖独立的 `openskydive run`、即时快捷命令、仅捕获单个应用、Background、Guide、模拟执行、历史重放、MCP 任务、语音或 Live。此功能不是沙箱；记忆可能过期、缺失或包含恶意内容，重要信息请独立核实。

## 数据和隐私

**启用后，MIRIX 及其 writer 可能收到比 planner 看到的更多的屏幕内容。** 规划间隙和任务结束时的全屏截图可能包含无关窗口或通知。选中的截图、输入文字、操作和回答都会发送出去。 初始化时也会将 writer 的密钥发送给 MIRIX。recall 内容会发送给 planner。不要在敏感桌面上使用。使用可信、专用的服务和客户端，服务端只供单人使用。用户 ID 不是访问控制；能连接同一服务端的其他客户端可能访问相同记忆。只监听本机并保护主机。

`OPENSKYDIVE_DATA_DIR`（默认 `~/.openskydive`）下的 `mirix/<scope>/` 按服务地址、用户和客户端密钥分隔。`longterm_spool/` 保存待写入的明文任务及截图；`longterm_brief.json` 缓存记录；`longterm_log.jsonl` 记录耗时、数量和错误。上游日志和生成的回答仍可能包含隐私。请保护本地文件。停用或清除本地状态不会删除服务端数据。

## 致谢与许可

[Open Skydive](https://github.com/Anil-matcha/open-skydive) 与原 Freefall 贡献者：MIT，见 [LICENSE.upstream](LICENSE.upstream)。客户端及测试改编自 [Memory for Skydive](https://github.com/HUST-AI-HYZ/memory-for-skydive)，调用 [MIRIX](https://github.com/Mirix-AI/MIRIX) HTTP 接口。集成采用 [Apache-2.0](LICENSE)，另见 [NOTICE](NOTICE)。本项目独立开发，非 OpenAI、MIRIX 或 Open Skydive 官方发布。
