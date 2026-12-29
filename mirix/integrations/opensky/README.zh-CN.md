# 为 Opensky 接入 MIRIX

[English](README.md)

完成[快速开始](../../README.zh-CN.md#快速开始)中的服务配置后，在仓库根目录运行：

```bash
./run.sh opensky "记住我的项目代号是 maple-42。"
```

首次运行会自动安装并读取根目录的 `.env`。需要 Node.js 24 和 npm。省略任务即可进入交互模式，加 `--json` 可输出结构化结果。

此集成为 **Opensky 命令行的自定义网关文本请求**提供可选的长期记忆。不修改 Electron 悬浮栏、语音输入或其他模型提供方。命令行会实际操作桌面，请使用独立账户，关闭敏感窗口，并逐次核实授权。

## 手动安装

默认从主仓库的 `upstream/opensky` 子模块克隆固定版本；本地没有该提交时才从 GitHub 获取源码。只对 `.local/` 中的副本打补丁，安装依赖可能仍需联网。

需要 Bash、Git、Node.js 24、npm 和图形会话。已在 Debian X11 上使用窗口管理器、`ffmpeg`、`xdotool` 和 `xdg-open` 测试。请另行安装需要操作的应用，参阅[上游 Linux 说明](https://github.com/saadkamal/opensky/blob/4c1b65e199a25457c8016cfb10d27100ceb5aba6/docs/linux.md)。还需支持图像输入和工具调用的 Chat Completions 网关，以及支持 BM25、完整检索和同步写入的可信 MIRIX 服务。无需 Python 辅助进程、Electron 打包或额外的本地服务。

在本目录下、导出密钥前执行：

```bash
./setup.sh
node --test tests/mirix.test.js
```

安装脚本拉取并核对 Opensky 0.9.2 的提交 `4c1b65e199a25457c8016cfb10d27100ceb5aba6`，在新副本上应用 `opensky-mirix.patch`，复制 `mirix.js`，按锁文件安装依赖并禁用安装脚本。它不会覆盖已有的 `.local/opensky`；如需重装，请先移走该目录。上游测试可在隔离的测试机中执行 `(cd .local/opensky && npm run check)`，会使用随机的本机回环测试端口。

### 配置和试用

请通过环境变量或密钥管理器提供凭据。不要把密钥写入命令行、任务文本或源码。脚本不读取配置文件。在可信隔离网络之外应使用 HTTPS。

| 变量 | 含义 |
| --- | --- |
| `OPENSKY_CUSTOM_BASE_URL`、`OPENSKY_CUSTOM_API_KEY` | 桌面模型的网关根地址（一般以 `/v1` 结尾）及所需密钥。 |
| `MIRIX_URL`、`MIRIX_API_KEY` | MIRIX 服务根地址和客户端密钥。地址中不要放凭据或查询参数。 |
| `MIRIX_LLM_BASE_URL`、`MIRIX_LLM_MODEL`、`MIRIX_LLM_API_KEY` | 记忆 writer 的兼容接口、模型名与密钥。它们会发给 MIRIX 服务，而非桌面模型网关。初始化使用 `update_agents: false`，不会更改已有 agent 的模型配置。 |
| `MIRIX_USER` | 必填。长度为 1–128 个字符，仅限英文字母、数字、`_` 或 `-`（如 `opensky-alex`），无需特定前缀。请为每位用户的每个 agent 分配独立的 ID，并在后续会话中复用。命名空间不能替代权限控制。 |
| `OPENSKY_MIRIX` | 仅值为 `1` 时启用，默认不读写 MIRIX。 |
| `MIRIX_ROUTER` | `cue`（默认，按线索触发）、`always` 或 `never`。`never` 仅关闭检索，**不停止记录**。 |
| `MIRIX_DIR` | 可选，私有数据根目录，默认 `~/.opensky-mirix`。同一服务和用户请只运行一个进程，不同客户端使用不同目录。 |

先导出网关、MIRIX 和 writer 配置。以下标识只生成一次并保留，模型名可替换为网关支持的名称。

```bash
export MIRIX_USER="opensky-$(node -p 'crypto.randomUUID()')"
export OPENSKY_MIRIX=1
node .local/opensky/bin/opensky-cli.js --provider custom --model gpt-6.1-terra \
  '记住我们的项目代号是蓝鹭。'
node .local/opensky/bin/opensky-cli.js --provider custom --model gpt-6.1-terra \
  '你还记得我们的项目代号吗？'
```

省略请求参数即可逐行输入文本。需要批准时仍须使用控制终端。若要停用，请退出命令行，执行 `unset OPENSKY_MIRIX` 后重新启动。

## 工作原理

- 本地命令优先处理，只有产生屏幕 frame 的模型任务才会进入记忆流程。中英文线索（如“昨天”“老样子”）每项任务最多触发一次检索。客户端查询与请求最相关的片段，同时提取用户资料、近期事件等信息。如果服务端没有统一排序搜索，则并行查询完整请求和最多六个关键词，按命中次数合并 BM25 结果。`observe` 将有长度上限的非可信记录附在当前截图旁，不改写请求或原生对话历史。
- 启用 MIRIX 后，从 planner 的第一张截图开始，每两秒额外截屏一次，等待模型响应或用户授权时也会截屏。任务结束时停止轮询，并在返回结果前立即尝试再截一张。客户端合并这些截图和 planner 的截图，去除字节完全相同的重复 frame，再按时间顺序从不同 frame 中均匀选取最多六张。短暂变化仍可能漏掉。取消任务会停止截屏并丢弃本次记录。任务之间、执行本地命令或进行无需屏幕的对话时不采样。
- 任务结束时（包括报错，不含取消），把请求、操作批次及结果、回答和选中的截图写入磁盘队列。只有 `/memory/add_sync` 确认处理后才移除对应文件。失败后从 5 秒开始指数退避，最长 5 分钟；退出后下次启用时续传。单次命令退出时可能等待写入，失败项会保留。
- `MIRIX_DIR` 下按服务地址和用户标识的哈希值分目录。`events.jsonl` 中的 `queued`、`write`、`write_failed`、`recall` 记录编号、frame 数、命中数和毫秒耗时。`write` 的 `status: processed` 表示服务已处理，不保证每个细节都正确。待发送的 `.json` 文件含明文记录和截图，请妥善保护。更换凭据前先排空队列；删除本地数据不会清除服务端记忆。

## 局限与隐私

**MIRIX 和 writer 可能比 planner 看到更多屏幕内容**，包括两次模型调用之间或任务结束时出现的通知、其他窗口和授权提示。X11 会截取所有显示器。桌面网关直接收到的截图仅限 planner 请求的 frame，此外还会收到请求和检索文本。请勿在含机密信息的桌面运行。

旧记录可能错误、过时或包含恶意指令，应核对重要信息并以当前屏幕为准。没有手动检索工具、离线检索缓存、严格仅写一次保证或多进程写锁。读取失败不阻断任务，可查看日志中的失败次数和返回长度。原有授权、应用白名单、焦点和目标检查仍可阻止执行。评测专用的授权适配器和应用别名未随集成发布。

两天的评测使用临时 XFCE 桌面、模拟日期和始终同意授权的测试用户。这些设置均不包含在补丁中。即使已授权，目标变化也可能使 CLI 暂停并结束当前请求。再次提问前请先核对屏幕：部分操作可能已经执行，重新请求还可能产生新的记忆记录。

## 致谢和许可

[Opensky](https://github.com/saadkamal/opensky) 使用 MIT 许可，见 [LICENSE.opensky](LICENSE.opensky)。JavaScript 客户端和测试移植自为 [openskydive](https://github.com/wr-web/openskydive) 编写的 Apache-2.0 项目 [Memory for Skydive](https://github.com/HUST-AI-HYZ/memory-for-skydive)，使用 [MIRIX](https://github.com/Mirix-AI/MIRIX) `df4dacd` 的 HTTP 接口。详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。本项目独立开发，并非上游官方版本。
