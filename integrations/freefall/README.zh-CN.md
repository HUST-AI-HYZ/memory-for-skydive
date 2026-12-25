# Freefall 的 MIRIX 长期记忆

[English](README.md)

完成[快速开始](../../README.zh-CN.md#快速开始)中的服务配置后，在仓库根目录运行：

```bash
./run.sh freefall "记住我的项目代号是 maple-42。"
```

首次运行会自动安装并读取根目录的 `.env`。默认以 dry-run 模式运行文字 planner。Linux 下启动脚本用 X11 和 `xdotool` 获取屏幕和指针位置，只支持 dry-run。可在任务后追加参数。

仅适用于 Freefall **Python planner 的文字任务**。需要存储或 recall 的每个任务都要使用 `freefall run --mirix --text ...`。不加 `--mirix` 时，即使已设置密钥，补丁也不会连接 MIRIX。它不修改打包版应用、`serve`、语音、MCP 或实时音频模式。

**平台限制：** 上游 Python CLI 的屏幕与输入接口面向 macOS 和 Windows。Linux 预览版的无界面 Rust 客户端拒绝 Drive 模式。Linux 实验使用了**仅用于测试**的 X11 输入后端，发布补丁不包含它。Linux 可安装并运行离线单元测试，但本脚本不能启用 Linux Drive。本次未实测 macOS 或 Windows 的原生输入。

两天的复测使用隔离的一次性 XFCE 桌面和模拟日期。模拟用户批准了 Freefall 的每个确认请求，并在暂停询问时回答“Yes, continue.”（是的，请继续）。补丁不包含模拟时钟或自动批准功能。在真实桌面上请保留确认机制，逐项审核操作。

## 手动安装

默认从主仓库的 `upstream/freefall` 子模块克隆固定版本；本地没有该提交时才从 GitHub 获取源码。只对 `.local/` 中的副本打补丁，安装依赖可能仍需联网。

在本目录中使用 Bash、Git、带 `venv` 的 Python 3.11 和网络连接。请自备可信的 [MIRIX](https://github.com/Mirix-AI/MIRIX) 服务，需支持 BM25 和同步写入（参考版本 `df4dacd`）。安装脚本不会部署或重新配置服务端。

```bash
./setup.sh
.local/venv/bin/python -m pytest -q tests
.local/venv/bin/freefall run --help
```

脚本将 [Freefall 固定版本 `67d3757`](https://github.com/walidboulanouar/freefall/tree/67d375713405aab12cea4bc5eadab121d822af71)（2026 年 12 月 18 日）检出到 `.local/freefall`，检查并应用含两个新模块的 `freefall-mirix.patch`，再将可编辑源码、开发依赖和 `aiohttp` 安装到 `.local/venv`。安装中断后再运行一次即可。用 `PYTHON` 选择解释器，或把其他目录作为第一个参数。Windows 请用 Bash，并将虚拟环境的 `bin` 换为 `Scripts`。

### 配置与使用

通过环境变量提供密钥，不要放在文件、命令行参数或任务文本中。先关闭含敏感信息的窗口。远程端点请用 HTTPS。初始化 agent 时 MIRIX 会收到**writer 的密钥**，请只连接可信服务，并分配独立、最小权限的凭据。

| 必填变量 | 用途 |
| --- | --- |
| `MIRIX_URL`、`MIRIX_API_KEY` | 服务根地址和客户端密钥 |
| `MIRIX_USER` | 稳定、非空、唯一的用户 ID。它是命名空间，不是权限控制 |
| `MIRIX_LLM_BASE_URL`、`MIRIX_LLM_API_KEY`、`MIRIX_LLM_MODEL` | MIRIX 可访问的兼容 OpenAI 接口的视觉 writer 地址、密钥与模型名 |

另行配置 Freefall planner。例如设置 `FREEFALL_OPENAI_COMPATIBLE_BASE_URL`（含 `/v1`）、必要时设置 `OPENAI_COMPATIBLE_API_KEY`，并将 `MODEL` 设为支持流式输出和图像输入的模型名。保持两次运行的环境不变：

```bash
agent=.local/venv/bin/freefall
"$agent" run --provider "openai-compatible:$MODEL" --decider local --mirix --text '记住我的项目名是蓝鹭。'
"$agent" run --provider "openai-compatible:$MODEL" --decider local --mirix --text '还记得我的项目名吗？'
```

默认演练模式不会操作键鼠，**仍然会截屏并发送数据**。仅在具备屏幕和输入权限、有人监督的受支持桌面上添加 `--live`。遵循上游的系统权限说明，保留安全确认。离线安全检查器不代表 planner 和记忆服务也在本地运行。

## 工作原理

- 中英文线索路由器识别过去的工作、习惯和个人清单。触发后，向 MIRIX 查询与请求最相关的片段，再加入缓存的用户资料、近期事件和待写入的结果。如果服务端没有统一排序搜索，则用 BM25 搜索完整请求和最多六个关键词，优先展示多次命中的记录。限长的记忆以不可信数据的形式进入当前任务的私有提示，不写入规划上下文日志。没有新增命令。读取失败时继续执行，recall 超时时间为 20 秒。
- **记忆服务器会收到更多屏幕内容，包括 planner 没看到的窗口。** 仅在启用记忆的任务期间，集成会约每两秒采集一次 Freefall 配置的显示器画面，同时保留 planner 截图，并在 planner 返回时立即重新截屏。按 JPEG 内容去重后，从不同画面中均匀选取最多六张，按顺序发送；若成功获取结束画面，则将它放在最后。请事先关闭敏感窗口与通知。等待写入队列清空时不再采集。两次采样之间短暂出现或筛选时被舍弃的内容仍可能遗漏。
- 每个返回结果的启用任务会将请求、命令回执、结果和选中的截图写入磁盘队列。后台通过 `/memory/add_sync` 写入，失败后退避重试，并刷新本地资料。初始化设置 `update_agents=false`。使用随附的服务端时，根目录的启动脚本会按 `.env` 更新 writer；其他已有 agent 保持不变。退出时最多等待十分钟，未完成的写入在下次启用时继续。依赖旧记忆前，请确认有 `write` 记录且队列已空。
- 嵌入使用：调用 `memory = freefall.mirix.configured_memory(Path(data_dir))`，用 `await memory.run(brain, text, capturer)` 替代 `brain.run`，传入该任务正在运行的 Freefall `Capturer`，并在 `finally` 中执行 `await memory.finish()`。每个任务使用新的 Brain，同一命名空间只使用一个 writer，始终使用同一事件循环。Freefall 的任务数据库独立保留。

## 局限与数据

在 `FREEFALL_DATA_DIR`（默认 `~/.freefall`）下，`mirix/<服务与用户的哈希值>/` 包含 `longterm_spool/`、`longterm_brief.json` 和 `longterm_log.jsonl`。队列和缓存**未加密**。保护好这些文件、Freefall 日志及服务端存储。不同账号或客户端密钥应使用不同的数据目录。请勿并发写同一队列。删除本地数据不会删除服务端记忆；删除未发送的队列会丢失记录。在仓库根目录运行 `./forget.sh freefall` 会同时删除两者。

没有敏感窗口自动过滤。回答和操作日志可能复述记忆。记录可能过时、不完整，甚至包含恶意文字。线索路由可能漏查或误查，模型不能另行主动搜索。截图数量、服务端提取和搜索摘要长度都可能影响结果。重试可能重复写入，入队前中断可能丢失当前任务。重要信息应以当前屏幕为准并再次核实。

## 致谢

[Freefall](https://github.com/walidboulanouar/freefall) 使用 MIT 许可证，见 [LICENSE-Freefall](LICENSE-Freefall)。客户端和测试改编自 [Memory for Skydive](https://github.com/HUST-AI-HYZ/memory-for-skydive) 的 [openskydive](https://github.com/wr-web/openskydive) 集成，使用 Apache-2.0 许可证（[LICENSE](LICENSE)、[NOTICE](NOTICE)）。[MIRIX](https://github.com/Mirix-AI/MIRIX) 为独立项目。本集成不是上游官方发行版。
