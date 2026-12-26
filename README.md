# job-fit-skill — 简历 × JD 岗位匹配评分（Agent Skill）

[![CI](https://github.com/Liooo0/job-fit-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/Liooo0/job-fit-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%20%7C%203.11%20%7C%203.13-blue.svg)](https://www.python.org/downloads/)

> **一句话定位**：把简历和 JD 贴给会用的 agent（如 Claude Code），它调**确定性规则引擎**给出可解释的五维匹配报告——总分 + 分档、技能命中、相关缺口、风险提示，再附面试追问建议。

**零 LLM 打分**：分数由纯 Python 规则引擎算出——同一份 JD 昨天今天分数一致，每个分数能解释到具体命中词。
只有直接运行本地 CLI 的评分步骤可以离线；若把简历/JD交给云端 agent 抽取或解读，内容会按该服务的数据政策处理，不能称为全流程离线。敏感简历先在本地提取、脱敏，再提供最小技能配置。

评分引擎是 [jobhunter-engine](https://github.com/Liooo0/jobhunter-engine)（零依赖、确定性、可独立安装）。

## 架构

```
简历(脱敏技能画像) + JD(文本/文件)
        │
        ▼
┌─────────────────────────────────────────────┐
│ agent(如 Claude Code) 读 SKILL.md             │
│  └─ 调 jobhunter-score CLI(jobhunter-engine)  │
└──────────────────┬──────────────────────────┘
                   ▼
┌─────────────────────────────────────────────┐
│ 确定性规则引擎(纯 Python, 零 LLM 零 Token)      │
│  关键词命中 → 五维加权(30/30/15/15/10)          │
│  → 总分分档 → 命中/缺口/风险清单                │
└──────────────────┬──────────────────────────┘
                   ▼
      五维匹配报告(agent 在其上补结论/追问)
```

- **评分层**：关键词层确定性计算——词表与权重来自你传入的 config，可定制
- **分发层**：本仓库只有 `SKILL.md` + 示例数据，评分引擎由 `jobhunter-engine` pip 包提供
- **同一输入永远同一分数**：这是与「把 JD 丢给大模型打分」的本质区别

## 试用（60 秒）

一键跑通（引擎缺失会自动安装）：

```bash
bash example/run_demo.sh
```

或手动安装后自行调用：

```bash
pip install "jobhunter-engine @ git+https://github.com/Liooo0/jobhunter-engine.git@v1.1.0"
```

优先提供脱敏技能画像和 JD；完整简历仅在你明确同意云端处理范围后再提供。也可以跳过 agent，直接在本地运行：

```bash
# 用示例配置（由 example/resume-sample.md 抽取而来）
jobhunter-score "AI应用工程师" \
  --desc-file example/jd-sample.txt \
  --salary "15-25K" --city 深圳 \
  --config example/config.sample.json
```

实际输出（在干净 venv 安装 `jobhunter-engine v1.1.0` 实跑，输出与 [`example/expected-output.txt`](example/expected-output.txt) 逐字一致）：

```
┌─ 岗位匹配报告 ──────────────────────────────────
│ 总分: 88/100 → 🚀 强烈推荐 (strong_apply)
├─ 五维明细 ───────────────────────────────────
│ 技术匹配 █████████░  95 ×30% →  28.5   技能命中: Python/FastAPI/RAG/Agent/知识库/工作流
│ 职业方向 █████████░  95 ×30% →  28.5   目标岗位命中: AI应用工程师
│ 经验匹配 ███████░░░  70 ×15% →  10.5   无明显经验表述
│ 文化匹配 ███████░░░  75 ×15% →  11.2   无文化风险/加分信号(默认75)
│ 地点通勤 █████████░  90 ×10% →   9.0   深圳=primary城市
├─ 技能命中: Python、FastAPI、RAG、Agent、知识库、工作流
├─ 相关缺口: 大模型
└─ 备注: target_roles 来自 config | 关键词层得分=60(目标岗位:AI应用工程师、技能匹配:Python/FastAPI/RAG) | 加权原始值=87.70
```

agent 在这份报告上补三件事：结论一句话、缺口是"可改"还是"硬伤"、以及每个缺口的面试追问。

## 可验证 demo

1. **CLI 直跑**：上面「试用」两段命令原样执行——在干净 venv 安装 `v1.1.0` 实跑，输出与 [`example/expected-output.txt`](example/expected-output.txt) 逐字一致，无需任何 API key、完全离线
2. **CI 三版本复现**：GitHub Actions 在 Python 3.9 / 3.11 / 3.13 上重复同一断言（见 [ci.yml](.github/workflows/ci.yml)）——「确定性」不是口头承诺
3. **Agent 集成**：把本仓库 `SKILL.md` + 一份脱敏简历 + 一个 JD 交给你的 agent，按 SKILL.md 指引得到带解读的报告

## 分档规则

| 总分 | 结论 |
|---|---|
| ≥75 | 🚀 强烈建议投（strong_apply） |
| 60-74 | ✅ 值得投（apply） |
| 45-59 | 🤔 观望（consider） |
| <45 | ⏭️ 建议跳过（skip） |

## 五维权重

技术匹配 30% · 职业方向 30% · 经验匹配 15% · 文化匹配 15% · 地点通勤 10%
（权重与词表可通过 `--config` 传入的自定义 config 调整，见引擎仓库的 README）

## 它在套件里的位置

| 项目 | 角色 |
|---|---|
| [job-fit-skill](https://github.com/Liooo0/job-fit-skill)（本仓库） | 最轻入口：贴简历+JD → 匹配分，免登录免配置 |
| [jobhunter-engine](https://github.com/Liooo0/jobhunter-engine) | 本仓库使用的评分引擎（零依赖、可独立安装） |
| [boss-zhipin-helper](https://github.com/Liooo0/boss-zhipin-helper) | Chrome 扩展：JD 即时提炼 / AI 回复 |
| [jobintel-dashboard](https://github.com/Liooo0/jobintel-dashboard) | 数据看板：4.7 万条岗位判定记录只读复盘 |

## 边界

- 只评分和解读，不做任何自动投递、不接触招聘平台
- 打分是关键词层的确定性计算，不构成对个人能力的评价
- 示例简历/JD 均为合成数据，不含真人信息
