# 为 DeskDive 接入 MIRIX 长期记忆

[English](README.md)

完成[快速开始](../../README.zh-CN.md#快速开始)中的服务配置后，在仓库根目录运行：

```bash
./run.sh deskdive "记住我的项目代号是 maple-42。"
```

首次运行会自动安装并读取根目录的 `.env`。未设置 `DESKDIVE_CONFIG` 时，启动脚本生成 dry-run 配置。以 “Remember” 开头的请求会加上 `Task:` 前缀，交给 planner 而非 DeskDive 的本地笔记命令。运行 `./run.sh deskdive --drain` 可完成待处理的写入。

在新任务中 recall 以前输入的要求、执行过的操作和看过的画面。本独立集成针对**本机、按轮次运行的 `deskdive run`**，已在 Linux/X11 和兼容 OpenAI Chat Completions 的接口上测试。默认关闭。启动脚本只为一条文字任务启用记忆，随后等待队列写完。

**隐私与安全：** 程序会操作真实桌面。请在有人监督的独立测试环境运行。agent 模型会收到 prompt、截图及 recall 到的记录；MIRIX 和 writer 会收到任务、操作、结果、最终回答及每个已完成任务最多六张截图，可能包含无关的隐私信息。recall 结果可能含敏感字段或恶意文本。标为“记录而非指令”不等于安全沙箱。请保护本地文件和进程环境，包括子程序可能继承的变量。仅使用可信服务；私有测试网络之外使用 HTTPS。不同用户不要共用身份。

## 手动安装

默认从主仓库的 `upstream/DeskDive` 子模块克隆固定版本；本地没有该提交时才从 GitHub 获取源码。只对 `.local/` 中的副本打补丁，安装依赖可能仍需联网。

在本目录运行。需要 Bash、Git、支持 Rust 2024 的工具链（测试版本 1.100.1）、C 链接器、含 `venv` 的 Python 3.11、可用的 X11 桌面及 DeskDive 常用工具（`gtk-launch`、`wmctrl`、`xdg-open`）。无需 Docker、GPU、语音服务或 MIRIX Python SDK。需已有兼容 `df4dacd` 的 MIRIX 服务，且**服务器**能访问支持图像的 writer。

```bash
./setup.sh
cp deskdive.example.toml deskdive.toml
```

安装脚本获取 `e7af275473f7f1c527a179fd448a9b01c5bb7a51`，仅在独立副本中检查并应用 [mirix.patch](mirix.patch)，创建 `.local/venv`，按上游锁文件构建 `.local/target/debug/deskdive`。`DESKDIVE_SRC` 可指定包含该提交的可信本地 Git 仓库；`PYTHON` 可指定解释器。重新安装前请移走 `.local/deskdive`，原仓库不会被改动。

修改复制出的 TOML 中的 `endpoint` 和 `model`，选择支持图像和工具调用的 Chat Completions 接口。也可用 `DESKDIVE_CONFIG` 指定其他配置文件。请先停止已有的 DeskDive 守护进程，避免命令转发到未启用本集成的进程。请在桌面浮层中亲自确认敏感操作。

### 配置与使用

在启动环境中导出以下变量。建议用密钥管理工具注入凭据，**不要**把密钥写入 TOML、脚本或命令历史。

| 变量 | 用途 |
| --- | --- |
| `OPENAI_API_KEY` | 示例 TOML 引用的 agent 模型凭据 |
| `MIRIX_URL`、`MIRIX_API_KEY` | MIRIX API 根地址及客户端凭据 |
| `MIRIX_USER` | 必填。长度为 1–128 个字符，仅限英文字母、数字、`_` 或 `-`（如 `deskdive-alex`），无需特定前缀。请为每位用户的每个 agent 分配独立的 ID，并在后续会话中复用。 |
| `MIRIX_LLM_BASE_URL`、`MIRIX_LLM_MODEL`、`MIRIX_LLM_API_KEY` | 初始化时发送给 MIRIX 的写入接口、模型和凭据。`update_agents=false`，不替换已有代理。 |
| `MIRIX_ROUTER` | 默认 `cue`（中英文线索），也可选 `always` 或 `never`。只控制自动 recall，模型仍能主动查询。 |
| `MIRIX_READ` | 默认 `fast`（关键词加本地缓存的用户资料、近期事件）；`full` 还会在前台调用 MIRIX 综合检索。 |
| `DESKDIVE_MIRIX_HOME` | 默认 `~/.local/share/deskdive-mirix`。队列、摘要缓存及元数据日志按服务地址和用户 ID 分开。ID 只是命名空间，不是权限控制。 |
| `MIRIX_TIME_SHIFT_HOURS` | 测试用时间偏移，默认零。只改记忆时间，不改系统时钟。 |

```bash
./run.sh '我们团队的项目名叫蓝鹭。请确认。'
./run.sh '上次我说团队项目叫什么名字？'
./run.sh --drain
.local/venv/bin/python -m pytest -q tests
```

## 工作原理

补丁只修改已有的 `src/models/exchange/bounded.rs`，另加 `mirix.rs`，使用 HTTP 推理层的消息、工具与完成路径，不改写 `memory.md`，也不改变执行权限。脚本将 `DESKDIVE_MIRIX_BRIDGE` 指向可信的 `bridge.py`。通过标准输入输出传送 JSON，不新增监听端口。Python 复用参考项目 `longterm.py` 的逻辑。路由器在原始请求前加入非指令性记录；模型也可单独调用只读 `recall` 工具，每任务最多两次。搜索时查询与问题最相关的片段；如果服务端没有统一排序搜索，则用 BM25 分别搜索完整问题及最多六个关键词，按重复命中次数合并。

任务完成时，原始要求、工具及执行结果、回答和从不同观察 frame 中均匀选取的 JPEG 会原子写入本地队列。recall 也可看到尚未写完的任务摘要。CLI 退出后，`run.sh` 依次发送、失败时指数退避重试。只有 `add_sync` 返回 `success=true` 且 `status=processed` 才算成功，最后刷新本地摘要。中断后队列保留。可在 `longterm_log.jsonl` 查看 `queued`、`write`、`write_failed` 和 `recall`。取得文件锁后最多等待一小时。更换凭据前应用相同配置执行 `--drain`。采用至少一次投递，响应丢失可能造成重复写入。不会自动删除远端记忆。

## 局限

- 仅支持本地文字 HTTP 推理任务，不涵盖实时语音、守护进程或 IPC、MCP、快捷直达操作和后台录屏。助手进程依赖 POSIX 文件锁，其他系统和接口尚未验证。
- 失败或取消的任务可能无法入队。每次桥接调用限时 20 秒，超时会警告并继续执行；入队失败时没有持久副本。前台综合检索也可能超时。
- 在原生 Linux X11 会话中，两种任务完成路径都会等待 500 毫秒让画面刷新，再按模型配置的尺寸上限截取整个虚拟桌面。截图可能包含 planner 没看到的内容。桥接程序把这张 JPEG 放在最后，删除字节完全相同的重复 frame，并从整个任务中均匀选取 frame，共不超过六张。日志中的 `completion_frame` 只表示已截图，并不表示已成功建立索引。不会持续录屏。
- 如果截屏失败或会话不受支持（包括设置了 `WAYLAND_DISPLAY`），桥接程序会退回使用 planner 的画面。页面刷新仍可能晚于截图，记忆也可能保留旧回答。重要变更请在屏幕上核实。请亲自在浮层中审核敏感操作，启动脚本不会代为批准。
- 暂停可能结束原有轮次。恢复后写入的记忆可能仅包含后续指令及其画面。在 40 次采用模拟日历、测试用户同意提示的 Linux/X11 合成跨日测试中，MIRIX 组通过 20/20，原版 0/20。测试在每天结束时发送队列，启动脚本则在每条命令后发送。五次通知更新测试中，即时回答仍然过时，但次日都 recall 了新会议安排。结果不能视为通用准确率。

## 致谢和许可

[DeskDive](https://github.com/lymvista/DeskDive) 由 lymvista 及贡献者开发，采用 MIT OR Apache-2.0，本集成选用 Apache-2.0。见 [LICENSE](LICENSE) 和上游原始 [NOTICE](NOTICE)；安装时保留第三方声明。改动包括可选的文字任务 recall、只读工具、任务记录、Python 桥接、脚本和测试。客户端及测试改编自 [Memory for Skydive](https://github.com/HUST-AI-HYZ/memory-for-skydive) 的 Apache-2.0 [openskydive](https://github.com/wr-web/openskydive) 集成，见[原声明](NOTICE.memory-for-skydive)。[MIRIX](https://github.com/Mirix-AI/MIRIX) 是独立运行的服务。本项目不代表上游官方。
