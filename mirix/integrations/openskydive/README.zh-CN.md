# 为 wr-web/openskydive 接入 MIRIX

[English](README.md)

完成[快速开始](../../README.zh-CN.md#快速开始)中的服务配置后，在仓库根目录运行：

```bash
./run.sh openskydive
```

首次运行会自动安装并读取根目录的 `.env`。打开 `http://127.0.0.1:29998` 输入任务。可在 agent 名称后加 `--no-open` 等控制台参数。

[补丁](ltm-mirix.patch)为 [openskydive](https://github.com/wr-web/openskydive) 的 `8d673ee` 版本增加根据 prompt 自动 recall、planner 的 `recall` 动作、任务和截图写入队列、笔记转发及额外的破坏性操作检查。它**不适用于** [Anil-matcha/open-skydive](../open-skydive/README.zh-CN.md)。二者的 Python 包同名，请使用独立的环境。

## 手动安装

请先完成[共同准备](../../README.zh-CN.md#快速开始共同准备)。需要 Python 3.11、Bash 和 Git。桌面控制在 Linux 上需要 X11、`xdotool` 和 `scrot`；在 macOS 上需要 `cliclick`、屏幕录制和辅助功能权限。仅在 Linux 上测试过。

在仓库根目录运行：

```bash
./setup.sh
.venv/bin/python -m pytest -q integrations/openskydive/tests
(cd .local/openskydive && ../../.venv/bin/python -m pytest)
./run.sh
```

根目录命令调用本目录脚本。安装时从 `upstream/openskydive`（不可用时从 GitHub）克隆到根目录的 `.local/openskydive`，仅对副本打补丁，并安装到根目录的 `.venv`。也可以直接在本目录运行 `./setup.sh` 和 `./run.sh`。

请在可丢弃的桌面上打开 `http://127.0.0.1:29998`，从严格策略开始并全程监督。控制台无身份验证，会执行真实输入。可在控制台停止任务或按 Ctrl-C 退出。截图和任务数据可能发送至 MIRIX 和所配置的模型。请保护本地队列和日志，并回到原始来源核实重要事实。参阅[配置、状态和测试](../../docs/usage.md)、[示例](../../examples/README.md)和[归属声明](../../../NOTICE)。
