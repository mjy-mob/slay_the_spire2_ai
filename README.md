# slay_the_spire2_ai

杀戮尖塔 2 AI 的数据与决策代码骨架。初始模型选用 [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B)（Apache-2.0，post-trained）。本仓库不含模型权重，也不会自动下载或运行模型。

## 当前状态

`spire_ai.py` 校验归一化决策记录、按 run_id 确定性切分并生成聊天格式样本；`test_spire_ai.py` 包含合成数据测试；`remote_policy.py` 提供可选的 HTTPS、OpenAI 兼容聊天接口适配器，并校验返回动作。它假设服务端支持该协议，尚未对实际服务验证。

这还不是可玩 AI：真实游戏状态/动作接口、原始轨迹转换、模型训练、服务部署和游戏内评估均未实现。合成数据测试在 Python 3.9.23 下通过（1 项）；远程适配器通过语法编译，但尚未对实际服务验证。

## 归一化输入

UTF-8 JSONL，每行一个决策；同一局的所有决策必须使用同一个非空 `run_id`。`state` 为对象，`legal_actions` 为非空对象列表，每项必须有唯一的非空字符串 `id`；`action_id` 必须是其中一个 id。下面仅是合成示例，不代表数据集的原始格式：

```json
{"run_id":"run-1","state":{"hp":70},"legal_actions":[{"id":"end"},{"id":"play"}],"action_id":"end"}
```

使用 Python 3 标准库，指定输入文件和一个尚不存在的输出目录：

```sh
python3 spire_ai.py normalized.jsonl data/sft-v1
python3 -m unittest -v
```

输出 `train.jsonl`、`validation.jsonl`、`test.jsonl`，每行含 `run_id` 和 system/user/assistant 消息。按 run_id 的 SHA-256 桶做 80/10/10 切分，同局不会跨集合；小数据集可能出现空集合。脚本将输入整体读入内存，请先核对规模。训练时还需使用模型对应的聊天模板、检查标签掩码和数据质量。

## 数据来源与后续工作

候选决策轨迹：[AlayaLab/AgenticSTS-trajectories](https://huggingface.co/datasets/AlayaLab/AgenticSTS-trajectories)。其中 `trajectories/` 与 `runs_history.jsonl` 为 CC BY 4.0；`competitors/` 有不同上游许可，暂不使用。使用前保留归属信息，核实版本、事件结构和许可，再实现从真实轨迹到本仓库格式的转换，并检查重复局及动作合法性。

[t22000t/slay-the-spire-2-cards](https://huggingface.co/datasets/t22000t/slay-the-spire-2-cards) 是卡牌元数据候选，不是决策轨迹。下一步应接入经过验证的游戏状态与合法动作来源、实现轨迹适配器，并在目标服务上测试模型协议和评估流程。

远程策略调用会把状态和合法动作发给所配置的服务；仅使用可信端点，不要把密钥提交到仓库。
