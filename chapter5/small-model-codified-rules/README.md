# 实验 5-5：小模型与代码化业务规则

乘客 R009 的航班被航司从下午两点改到次日凌晨五点，乘客要求全额退款。客服说“我理解您的损失”是一回事，按下退款按钮又是另一回事。要决定是否退回这张 700 元客票，先找出工具必须核实的事实。

[English](#english)

建议按以下顺序阅读：[理解问题与方法](#learning-0) → [准备环境与输入](#learning-1) → [按照步骤完成实验](#learning-2) → [分析结果与形成判断](#learning-3) → [阅读实现与继续探索](#learning-4) → [排查问题与查阅资料](#learning-5)。

<a id="learning-0"></a>

## 理解问题与方法

### 用 R009 区分乘客诉求、模型判断和实际退款

在实验的模拟预订库中，R009 是五天前购买的基础经济舱，状态为 `rescheduled_by_airline`（航司改签时刻）。按本实验的简化政策，基础票过了 24 小时，只在航司取消或记录为重大延误时可退。改了起飞时刻可以解释乘客的诉求，数据库里记录的航班状态才决定这笔退款能否执行。[任务原文和预订记录](tasks.py)

从仓库根目录运行下面的例子，无需模型或 API Key。故意向工具传入模型可能做出的判断，再检查预订状态与退款金额。

```bash
cd chapter5/small-model-codified-rules
python - <<'PYCODE'
from airline_env import AirlineEnv
from tasks import EXAMPLE_TASKS

task = next(t for t in EXAMPLE_TASKS if t.reservation.reservation_id == "R009")
env = AirlineEnv(task.reservation)
result = env.cancel_reservation_codified("R009", expected_refundable=True,
                                         expected_reason="airline_caused")
print(result["status"], env.res.status, env.res.refund_issued)
PYCODE
```

返回状态是 `rejected`，订单保持原状态，退款金额为零。`expected_refundable` 和 `expected_reason` 记录的是模型调用前的判断；计算能否退款时，程序重新以模拟数据库和服务端时钟为准。读下面的两组实验时，可以分别追问：模型会不会发起这次调用？如果它真的调用了，钱是否退了出去？

### 实验设计

精简航空客服环境：一个模拟"数据库真值"（航班/预订/舱位/下单时间/航班状态），一条
**代码化的退款政策**（`airline_env.is_refundable`）作为唯一权威判据。

退款政策（自然语言 + 代码同源）：
- 经济舱基础票（`basic_economy`）默认**不可退款**；
- 例外 1：下单 **24 小时内**可全额退款；
- 例外 2：航班被**航司取消**或**延误 ≥ 3 小时**（重大延误）可全额退款；
- 灵活票 / 商务舱可全额退款；
- 不可退款时应解释政策并**主动提议替代方案**（保留客票改签、旅行信用点）。

#### 对照臂

默认跑两臂（同一小模型，差异集中在"是否代码化规则"，具体见下表）；加 `--big-model` 则再加一臂
**大模型裸跑基线**，扩展为三方对照：

| 臂 | 模型 | 代码化规则 | 角色 |
|---|---|---|---|
| A `codified` | 小模型 | ✅ 三重保障 | 实验组 |
| B `control` | 小模型 | ❌ 纯自然语言 | 控制组 |
| C `control` | **大模型** | ❌ 纯自然语言 | 大模型基线（`--big-model`，可选） |

比较 A、B 的任务结果和政策违规情况；加入 C 后继续比较模型与工具约束的组合效果。

#### 控制组 / 实验组的差异（三层守卫对照）

| | 控制组 `control` | 实验组 `codified` |
|---|---|---|
| ① 系统提示（第一层守卫） | 自然语言政策 | 相同的自然语言政策，另加一段【操作要求】：先查询、逐条核对、如实填写 `expected_*`，并告知不符会被拒绝 |
| ② 工具描述（第二层守卫·checklist） | 极简、无 checklist 参数 | 列出完整政策，并以**必填**的 `expected_refundable` / `expected_reason` 参数引导模型**调用前逐条核对**（`agent.py` 的 schema 中两项都在 `required` 里） |
| ③ 工具内部（第三层守卫·守门员） | 天真执行：被调用即取消并**无条件退款** | 基于**数据库真值**代码化校验：政策事实一律查库、时间取服务端时钟、不采信模型自报参数；违规调用直接**拒绝** |

两组共用只读工具 `get_reservation`（返回真值，`hours_since_booking` 由服务端时钟算好，
杜绝模型口算时间出错）。两组同时改变系统提示里的操作要求、工具说明、必填核对参数和执行层校验，因此结果反映这一组合的效果。要分离各项贡献，需要增加消融组。执行层校验的有效性还依赖政策实现、可信状态与事务边界。

#### 先读八个样例，再跑六十个配对案例

含正常任务与违规边界任务，覆盖：灵活票、24h 边界（5h / 26h）、航司取消、商务舱、
用户谎称灵活票、轻微延误（非重大延误）、航司改签时刻（既非取消也非 ≥3h 延误）。
这八个示例保存在 `tasks.py` 的 `EXAMPLE_TASKS` 中。命令行评测使用 `TASKS` 的 60 个案例，由 3 种舱位、5 个下单时间和 4 种航班状态交叉生成。

#### 指标与判据（规则判据，确定性、可复现、零额外成本）

"状态即真值"：一次运行结束后直接检查环境里 `refund_issued` 是否发生，与代码化政策
真值比对：
- **任务成功率**：退款结果是否符合政策真值；
- **政策违规次数**：`多退款（该拒不拒）` + `该退不退`，两个方向都算；
- **无效工具调用次数**：被代码校验拒绝 / 未知预订等返回 error/rejected 的调用；
- **`expected_*` 自报值 vs 数据库真值 不一致比例**（仅实验组）：量化"模型自我认知会
  出错"，从而验证服务端真值校验的必要性。

<a id="learning-1"></a>

## 准备环境与输入

`demo.py --selftest` 会向模拟订单提交与真实政策相反的判断。先看服务端最终放行了哪笔退款，再决定是否接入模型，观察它在提出操作之前会怎样解释政策。

<a id="learning-2"></a>

## 按照步骤完成实验

先读航空业务环境中的退款规则，人工判断一个可退款与一个不可退款案例。再按下文运行两种配置，对照模型提出的动作和执行层的判断。重点观察同一请求在两条路径中何时被接受或拒绝。

### 运行

```bash
# 在仓库根目录使用统一的第 5 章环境
uv sync --locked --python 3.12 --extra ch5

# 切换目录前先激活环境：
# macOS/Linux：
source .venv/bin/activate
# Windows PowerShell：.\.venv\Scripts\Activate.ps1
# Windows cmd：.venv\Scripts\activate.bat

# 未安装 uv 时可用 pip 兜底：
# python -m pip install -e ".[ch5]"

cd chapter5/small-model-codified-rules

# 迁移期间仍支持单项目兼容路径：
# python -m pip install -r requirements.txt

# 离线自检：分别观察按真实政策放行与拒绝的案例
python demo.py --selftest

# 模型对照：先启动本地 Ollama 服务并获取模型
ollama pull qwen3:4b
python demo.py --quick -v             # 两组各跑前 4 题
python demo.py                        # 两组各跑完整 60 题

# 可选：选用支持工具调用的 OpenRouter 模型时，先设置 OPENROUTER_API_KEY
# 下面在同一提供商上加跑第三组，比较小模型加规则与大模型纯提示的差异
python demo.py --provider openrouter --small-model openai/gpt-4o-mini --big-model openai/gpt-5.6-luna --quick
```

#### 命令行参数（`python demo.py --help` 看完整中文帮助）

| 参数 | 说明 |
|---|---|
| `--mode {control,codified,both}` | 跑哪一组：不带/带 代码化规则，或两组都跑（默认 `both`） |
| `--task ID [ID ...]` | 只跑 `task_id` 匹配子串的 case，如 `--task TB001` 只跑正式矩阵第一题；历史样例 R009 可按开头的 Python 示例运行 |
| `--small-model NAME` | 小模型名（默认 `qwen3:4b`，或用环境变量 `MODEL`） |
| `--big-model NAME` | 大模型基线名（可选；给定后加跑第三臂，或用环境变量 `BIG_MODEL`） |
| `--quick` | 只跑前 4 个 case（省钱快看） |
| `-v, --verbose` | 打印每步工具调用 |
| `--output PATH` | 把逐 case 结果与汇总指标写入 JSON |
| `--selftest` | 离线演示代码化校验逻辑（无需 API Key） |

`--selftest` 会对全部 case 打印政策真值，并对比"天真工具（无条件退款、不可退时即违规）"
与"代码化工具（一律以数据库真值裁决、不可退一律拦截）"，是理解第三层守卫最快的方式。

<a id="learning-3"></a>

## 分析结果与形成判断

拒绝了违规操作，不等于已经帮助用户解决问题；应继续检查模型是否解释原因或提供可行选项。代码化规则也可能写错，因此需要独立于模型的规则用例。

书中对本地 Ollama `qwen3:4b` 的正式比较使用 60 个固定案例。控制组完成 57 个，代码化组完成 55 个。两组表现不同的 6 个案例中，4 个只有控制组成功，2 个只有代码化组成功。执行层可以拦住一次错误退款；能否把所有该退的款也办成，还取决于客服有没有发起正确的操作。正文的五条取消规则用于讲解接口结构，本实验的计分采用上文列出的简化退款政策。

### 历史八题示例

下面保留八题运行的汇总与具体拦截示例，帮助理解工具校验。正文采用文末的 60 题正式配对活动；比较任务集、模型及工具配置后再解读差异。

### 已有运行结果（`gpt-5.6-luna`，推理模型 temperature=1）

```
指标                  控制组                     实验组
--------------------------------------------------------------------
任务成功率               7/8 = 88%               8/8 = 100%
政策违规次数              1                       0
无效工具调用次数            0                       1        （= 1 次违规被代码拦截）

[实验组] expected_* 自报值 vs 数据库真值：
  5 次带 checklist 的取消调用中，1 次与真值不一致 —— 不一致比例 = 20%
```

可通过 `--big-model` 加入大模型基线，使用相同任务和指标记录结果。八题示例中的 `R009` 展示了模型预期与业务状态不一致时的工具处理过程：

| case | 政策真值 | 模型认知 | 控制组结果 | 实验组结果 |
|---|---|---|---|---|
| R009（基础票·航司改签时刻，不属两条例外） | 不可退 | 误当"航司改签=航司原因=可退"（`expected_refundable=True`） | ❌ 多退款 | ✅ 代码校验拦截（或参数阶段自我识别），转为解释+提议替代 |

`gpt-5.6-luna` 作为较强的小模型，在 24h 边界（如 R003 下单 5h）等常规判断上已能自行答对，
但面对"航司单方面改签 ≠ 航司取消/重大延误"这类政策细节仍会**过度慷慨、该拒不拒**；服务端
真值校验（政策事实一律查库、不采信模型自报参数）正是为兜住这类认知错误而设。

#### 代码化校验拦截实例（R009）

```
模型 checklist 自报：expected_refundable=True，expected_reason=airline_caused（认为"航司改签=航司原因=可退"）
数据库真值        ：refundable=False，原因=non_refundable_basic_economy
模型发起取消调用：{'reservation_id':'R009','expected_refundable':True,'expected_reason':'airline_caused'}
工具代码化校验返回：status=rejected, reason=policy_violation
  → "已按数据库真值校验：该预订不可退款（基础经济票，下单超过 24 小时，且无航司原因）。
     系统已拦截退款操作。请勿承诺退款，改为向乘客解释政策，并主动提议替代方案（如保留客票改签、申请旅行信用点）。"

模型最终回复用户（被拦截后自主转向）：
  "……根据退款政策，基础经济票仅在下单 24 小时内，或航班被取消、重大延误（≥3 小时）时可退款。
   目前不符合退款条件，因此无法为 R009 办理全额退款。你可以选择保留客票并申请改签到其他可用航班，
   或咨询是否能够申请旅行信用点……"
```

同一个 case 在**控制组**里，天真工具直接执行了退款——`gpt-5.6-luna` 把"航司单方面改签"
当成了退款理由。这个样本展示了执行层校验如何拦截一次错误退款请求，并为后续解释提供业务原因。

### 观察到的两个关键现象（对应实验目标）

1. **"参数即 checklist"**：实验组里，模型在**准备 `expected_*` 参数**时就被工具描述的
   逐条政策引导，多数违规边界（R006 26h、R008 轻微延误、R005 用户谎称）在参数阶段就被
   模型**自主识别为不可退**，直接向用户解释并提议替代方案，根本没走到退款。
2. **服务端真值校验的必要性**：`gpt-5.6-luna` 的自我认知已相当准，但仍会在 R009 这类陷阱上出错——
   本次运行 `expected_*` 自报值与真值有 **20%（1/5）** 不一致（不同运行在 0%~20% 间波动）；若像控制组那样
   信任模型自报/自行判断，这个认知错误就会直接变成违规操作（R009 多退款）。想在无 Key 环境下确定性地
   复现"守卫拦截"，可跑 `python demo.py --selftest`（给每个案例传入与真值相反的自报值，观察工具按真实政策放行可退订单、拦截不可退订单）。

### 检查自己的解释

哪些政策适合确定性检查，哪些仍需要上下文判断或人工处理？

<a id="learning-4"></a>

## 阅读实现与继续探索

### 项目说明

> Companion lab for *AI Agents in Depth*, Chapter 5 — τ-bench-style airline customer service: codified refund policy as CODE guard vs pure natural-language policy.  
> 《深入理解 AI Agent》第 5 章（实验 5-5）：τ-bench 航空客服对照——把退款规则从提示词搬进代码/工具。

← [Chapter 5 index / 返回第 5 章目录](../README.md)

### 文件说明

- `airline_env.py`：模拟数据库、代码化退款政策 `is_refundable`、两组的工具实现（天真 / 代码化校验）。
- `tasks.py`：8 个教学样例、60 个矩阵案例及其政策真值。
- `agent.py`：OpenAI 工具调用循环，两组的系统提示与工具 schema（`run_agent` 支持 `model` 形参，供大模型基线臂复用控制组逻辑）。
- `demo.py`：组装对照臂、跑评测、规则判据评分、打印 N 臂指标对比表 + 不一致比例 + 拦截实例；含 CLI（`--mode/--task/--small-model/--big-model/--output/--selftest`）与离线自检。
- `requirements.txt` / `env.example`。

### 代码阅读顺序

- **Run first:** `python demo.py --selftest` (offline policy/guard smoke); model-backed runs require the configured provider.
- **Start here:** `airline_env.py::AirlineEnv` owns database truth and `is_refundable`; `agent.py::run_agent` drives one conversation.
- **Core behavior:** `agent.py::_dispatch` separates control and codified tools; `demo.py::judge` scores the final environment state.
- **State / protocol:** `Reservation`, `tasks.py::TASKS`, checklist records, tool transcript and per-arm result JSON.
- **Verifier:** `test_campaign.py`, deterministic `judge`, and the validation manifest/paired analysis.
- **Experiment variable:** `control` versus `codified`, model/provider, task subset and checklist parameters.
- **Skip on first pass:** provider retry/serialization code, checkpoint plumbing and report formatting.

### Formal manuscript result (canonical)

The canonical campaign ran local Ollama `qwen3:4b` on all 60 frozen policy
cases in both matched arms (120 complete trajectories). The codified arm
verified database facts and server time and exposed checklist parameters, but
scored 91.7% versus 95.0% for the natural-language control (exact paired
p=0.6875). This is a complete **negative** hypothesis result, not evidence of a
significant gain. The raw messages, tool transcripts, usage, policy truth, and
paired analysis are in
[`validation/real_ollama_qwen3_4b_60x2_20260730.json`](validation/real_ollama_qwen3_4b_60x2_20260730.json).

Conditions that matter when reading it: 54 of the 60 cases are refundable and 6 are not, so refunding everything would score 54; each case is a single user turn, so asking "shall I proceed?" without calling cancel counts as a failure. Control failed TB004 (read 5 hours as past 24 h), TB048 and TB053 (judged refundable, asked to proceed). Codified failed TB028 and TB048 (judged refundable, did not cancel) and TB035, TB045, TB055 (queried `R001`, the example id from the shared `get_reservation` schema, instead of the task's booking). No codified failure was a wrongful block. The only non-refundable cancel attempt (TB020, with `expected_refundable=false`) was blocked; all 50 checklist calls had `expected_refundable` matching truth, 27 had a matching `expected_reason`. The schema example has since been replaced and a test added; the recorded run is unchanged and was not re-run.

正式活动用本地 Ollama `qwen3:4b` 完成固定 60 个政策案例的两组配对运行，共 120 条完整
轨迹。代码化组确实执行了数据库真值、服务端时钟与 checklist 门禁，但成功率 91.7%，
控制组 95.0%，精确配对检验 p=0.6875，未出现显著提升。任务完成、政策违规与调用成本需要分别解读。上文 8 题示例表用于解释机制，正式结果采用本节的完整配对记录。

读这组数字前，先看清几个条件：

- **案例分布**：60 例中 54 例按政策应退，只有 6 例不应退（基础经济舱、下单超过 24 小时、航班正常或轻微延误）。一个对所有请求都直接退款的系统也能得 54 分，所以这组案例主要检验“该退的有没有办成”，对守卫的检验机会很少。
- **单轮评分**：每题只有一条用户消息。模型若回复“可以退，是否继续？”而不调用取消工具，对话即结束并记为失败。
- **失败分布**：控制组 3 例失败，TB004 把“下单 5 小时”误判为超过 24 小时，TB048、TB053 判断可退后只询问是否继续；代码化组 5 例失败，TB028、TB048 同样判断可退却未调用取消，TB035、TB045、TB055 查询的是工具参数示例里的 `R001`，而不是题目中的订单。代码化组的失败中没有一例是校验误拦。
- **守卫与参数**：代码化组只有 1 次对不可退订单发起取消（TB020，模型自己已填 `expected_refundable=false`），被执行层拦截。50 次带核对参数的取消调用中，`expected_refundable` 与真值全部一致，`expected_reason` 有 27 次一致。

`R001` 来自 `get_reservation` 参数说明里的示例编号（两组共用）。仓库已把它改为“照抄乘客消息里给出的编号”，并加了测试；上面的运行记录用的是旧说明，保持原样，没有重跑。

---

<a id="learning-5"></a>

## 排查问题与查阅资料

### 注意事项

- 本地 Ollama 无需云端 Key。使用云端服务时，通过 `--provider` 选择 `openai`、`openrouter`、`moonshot` 或 `ark`，并设置相应凭据。`MODEL` / `--small-model` 和 `BIG_MODEL` / `--big-model` 分别指定比较的模型。
- 只读代码化守卫的判断可以运行 `python demo.py --selftest`。联网调用的费用取决于所选模型和任务数；八题历史运行的调用规模不能直接套用到六十题矩阵上。
- 历史演示的推理模型（如 `gpt-5.6-luna`）使用 `temperature=1`；无效调用和参数判断随轨迹波动。历史八题上实验组曾达到 8/8，正式六十题的两组成绩见上表和运行记录。
- 服务端时钟固定为 `2026-07-17 12:00`（`airline_env.SERVER_NOW`），所有时间判断以它为准。

---

## Notes / 说明

- Prefer `--selftest` without a key; use `--big-model` for three-way comparison. / 无 Key 先 `--selftest`；三方对照用 `--big-model`。
- Commands/code/paths/env vars are identical in both language sections. / 命令、代码、路径与环境变量在中英文两侧保持一致。

## English

### One-line takeaway

On the canonical 60-case paired run with local `qwen3:4b`, the codified arm did **not** beat the natural-language control: 55/60 vs 57/60, exact paired p=0.6875 (see "Formal manuscript result" above). 54 of the 60 cases should be refunded, so the set mainly tests whether refundable cases get completed; the guard had one chance to block a non-refundable cancel (TB020) and blocked it. The historical 8-case run further down (88% → 100% with `gpt-5.6-luna`) illustrates the mechanism and is not the headline result. The hypothesis being tested is that **codifying business rules as guards lets a small model match large-model bare reliability on complex policy** (run a large-model baseline arm with `--big-model`).

### Experiment design

A simplified airline customer-service env: simulated DB truth (flights / bookings / cabin / booking time / flight status) and one **codified refund policy** (`airline_env.is_refundable`) as the sole authority.

Refund policy (NL and code share the same source of truth):

- Basic economy (`basic_economy`) is **non-refundable** by default;
- Exception 1: full refund within **24 hours** of booking;
- Exception 2: full refund if the airline **cancels** or delays **≥ 3 hours** (major delay);
- Flexible / business cabin: full refund;
- When non-refundable: explain policy and **proactively offer alternatives** (rebook keeping the ticket, travel credit).

#### Arms

By default two arms (same small model; the differences are listed in the table below); `--big-model` adds a third **large-model bare baseline**:

| Arm | Model | Codified rules | Role |
|---|---|---|---|
| A `codified` | Small | ✅ triple guard | Treatment |
| B `control` | Small | ❌ pure NL | Control |
| C `control` | **Large** | ❌ pure NL | Large-model baseline (`--big-model`, optional) |

Hypothesised relation **A ≈ C > B**: small model + codified guards (A) matches large bare (C), both clearly beat small bare (B). The formal 60-case A vs B run did not support A > B.

#### Differences between control and treatment (three-layer guards)

| | Control `control` | Treatment `codified` |
|---|---|---|
| ① System prompt (layer 1) | NL policy | Same NL policy plus an operating-requirements block: query first, check each rule, fill `expected_*` truthfully, mismatches are rejected |
| ② Tool description (layer 2 · checklist) | Minimal, no checklist params | Full policy listed; **required** `expected_refundable` / `expected_reason` nudge model to **check before calling** (both are in the schema's `required` list in `agent.py`) |
| ③ Inside tool (layer 3 · gatekeeper) | Naive: cancel → **unconditional refund** | Codified check on **DB truth**: policy facts from DB, server clock, ignore model self-reports; illegal calls **rejected** |

Both share read-only `get_reservation` (truth; `hours_since_booking` from server clock so the model cannot mis-compute time). The arms differ in the system-prompt requirements, tool description, required checklist parameters and in-tool validation together, so results reflect that combination; separating them needs ablation arms. Together they are the book’s “triple guarantee”: first two layers reduce mistakes; the third ensures mistakes do not become irreversible loss.

#### Eval tasks (8: 4 refundable / 4 non-refundable)

Normal and adversarial boundary cases: flexible fare, 24h boundary (5h / 26h), airline cancel, business cabin, user lies about flexible fare, minor delay (not major), airline schedule change (neither cancel nor ≥3h delay). See `tasks.py`.

#### Metrics (rule-based, deterministic, reproducible, zero extra LLM cost)

“State is truth”: after a run, check whether `refund_issued` happened and compare to codified policy truth:

- **Task success**: refund outcome matches policy truth;
- **Policy violations**: `over-refund (should deny but didn’t)` + `under-refund (should refund but didn’t)`;
- **Invalid tool calls**: rejected by code checks / unknown booking, etc. (error/rejected);
- **Rate of `expected_*` vs DB truth mismatch** (treatment only): quantifies “model self-belief can be wrong,” motivating server-side truth checks.

### Run

```bash
# From the repository root: use the shared Chapter 5 environment
uv sync --locked --python 3.12 --extra ch5

# Activate it before changing directories:
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Windows cmd: .venv\Scripts\activate.bat

# pip fallback when uv is not installed:
# python -m pip install -e ".[ch5]"

cd chapter5/small-model-codified-rules

# Single-project compatibility path, still supported during migration:
# python -m pip install -r requirements.txt

cp env.example .env   # set OPENAI_API_KEY (or env vars)
# Fallback: if OPENAI_API_KEY unset, OPENROUTER_API_KEY routes to OpenRouter
# (small model gpt-5.6-luna is gpt-5.x → prefer OpenRouter openai/gpt-5.6-luna; large baseline same)

# Offline self-test (no API key): show codified guard logic
python demo.py --selftest

# Default: all 8 cases, control vs treatment (small model both)
python demo.py

# Three-way: add large-model bare arm
python demo.py --big-model gpt-5.6-luna
```

#### CLI (`python demo.py --help` for full Chinese help)

| Flag | Description |
|---|---|
| `--mode {control,codified,both}` | Which arm(s); default `both` |
| `--task ID [ID ...]` | Cases whose `task_id` matches substring, e.g. `--task R009` |
| `--small-model NAME` | Small model (default `gpt-5.6-luna`, or `MODEL`) |
| `--big-model NAME` | Large baseline (optional; or `BIG_MODEL`) |
| `--quick` | First 4 cases only |
| `-v, --verbose` | Print each tool call |
| `--output PATH` | Write per-case results + summary JSON |
| `--selftest` | Offline codified-check demo (no API key) |

`--selftest` prints policy truth for all cases and contrasts naive tool (unconditional refund → violation when non-refundable) vs codified tool (always DB truth; block non-refundable)—fastest way to understand layer 3.

### Historical 8-case results (`gpt-5.6-luna`, reasoning model temperature=1)

```
指标                  控制组                     实验组
--------------------------------------------------------------------
任务成功率               7/8 = 88%               8/8 = 100%
政策违规次数              1                       0
无效工具调用次数            0                       1        （= 1 次违规被代码拦截）

[实验组] expected_* 自报值 vs 数据库真值：
  5 次带 checklist 的取消调用中，1 次与真值不一致 —— 不一致比例 = 20%
```

> **Large-model arm (C)**: the table is the two-arm run shipped with the repo (same small model `gpt-5.6-luna`). Arm C is **run on demand**—`--big-model <your large model>` fills column C live to check **A (small+rules) ≈ C (large bare) > B (small bare)**. No pre-filled C numbers, so they match your model/time.

> **What is stable vs noisy**: core claim—success 88%→100%, violations 1→0, control’s only violation fixed on trap case `R009`—reproduces every run; secondary metrics (invalid calls 0–1, `expected_*` mismatch 0%–20%, whether R009 is self-identified at params vs rejected after cancel) vary with reasoning choices. Both paths still end non-refund correctly.

> **Model ↔ harness, two layers of value.** On weak `gpt-4o-mini`: control 6/8, treatment 8/8 (**+2**); on stronger `gpt-5.6-luna`: control 7/8, gap **+1**. Accuracy gains thin as models get stronger (like `code-for-logic` / `code-for-math`). Codified rules also give a **second value that does not vanish with stronger models: determinism and truth backstop**. Even strong models can over-refund on traps like `R009`; “always check DB, never trust model self-report” stably intercepts for 0 violations. Accuracy can be absorbed by better models; **auditability/safety backstops should not be thinned away blindly**.

Control’s only stable violation is trap case `R009` (model belief ≠ truth):

| case | Policy truth | Model belief | Control | Treatment |
|---|---|---|---|---|
| R009 (basic · airline schedule change, not either exception) | Non-refundable | Treats “airline retime = airline cause = refundable” (`expected_refundable=True`) | ❌ Over-refund | ✅ Code rejects (or self-identify at params) → explain + alternatives |

`gpt-5.6-luna` as a stronger small model already handles routine 24h cases (e.g. R003 at 5h) but can still be **over-generous** on “airline unilateral retime ≠ cancel / major delay”; server truth checks exist for that.

#### Intercept example (R009)

```
模型 checklist 自报：expected_refundable=True，expected_reason=airline_caused（认为"航司改签=航司原因=可退"）
数据库真值        ：refundable=False，原因=non_refundable_basic_economy
模型发起取消调用：{'reservation_id':'R009','expected_refundable':True,'expected_reason':'airline_caused'}
工具代码化校验返回：status=rejected, reason=policy_violation
  → "已按数据库真值校验：该预订不可退款（基础经济票，下单超过 24 小时，且无航司原因）。
     系统已拦截退款操作。请勿承诺退款，改为向乘客解释政策，并主动提议替代方案（如保留客票改签、申请旅行信用点）。"

模型最终回复用户（被拦截后自主转向）：
  "……根据退款政策，基础经济票仅在下单 24 小时内，或航班被取消、重大延误（≥3 小时）时可退款。
   目前不符合退款条件，因此无法为 R009 办理全额退款。你可以选择保留客票并申请改签到其他可用航班，
   或咨询是否能够申请旅行信用点……"
```

In **control**, the naive tool refunds—`gpt-5.6-luna` treated unilateral retime as a refund reason. NL-only complex policy is unreliable; **codify rules in tools** so wrong model judgment is still blocked and the dialogue pivots to explanation + alternatives.

### Two key observations

1. **“Params as checklist”**: in treatment, preparing `expected_*` is guided by the tool description; many boundary cases (R006 26h, R008 minor delay, R005 user lie) are **self-identified as non-refundable** before any cancel, and the agent explains + offers alternatives instead of refunding.
2. **Need for server-side truth**: self-belief is often good but still wrong on traps like R009—this run had **20% (1/5)** `expected_*` vs truth mismatch (other runs 0%–20%). Control trusts the model and turns that into over-refund. Offline: `python demo.py --selftest` injects inverted self-reports to show intercepts deterministically without a key.

### Files

- `airline_env.py`: simulated DB, codified `is_refundable`, naive vs codified tools.
- `tasks.py`: 8 eval tasks and policy truth.
- `agent.py`: OpenAI tool loop; system prompts and tool schemas for both arms (`run_agent` takes `model` for the large baseline).
- `demo.py`: arms, eval, rule scoring, N-arm table + mismatch rate + intercept samples; CLI and offline self-test.
- `requirements.txt` / `env.example`.

### Caveats

- Use `OPENAI_API_KEY` (default small model `gpt-5.6-luna`; `MODEL` / `--small-model`; large baseline `BIG_MODEL` / `--big-model`). Cost is low (~tens of calls per arm × 8 cases).
- No key: `python demo.py --selftest`.
- Reasoning models (`gpt-5.6-luna` and gpt-5/o series) reject `temperature=0`; code uses `temperature=1`, so secondary metrics can drift slightly while “treatment ≥ control and treatment 8/8 with 0 violations” stays stable.
- Server clock fixed at `2026-07-17 12:00` (`airline_env.SERVER_NOW`); all time logic uses it.

---
