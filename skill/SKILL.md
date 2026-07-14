---
name: hackathon-radar
description: |
  黑客松雷达——扫描国内黑客松/开发者大赛/AI 应用赛，生成每日简报，重点整理「报名方式」（报名截止、报名入口、主办方、奖金、赛题方向），并推送到飞书 + 邮件。
  触发词：「黑客松雷达」「扫黑客松」「扫一下黑客松」「最近有什么黑客松」「黑客松推送」「hackathon-radar」「有什么 AI 大赛报名」「跑一遍黑客松」。
  即使用户只说「看看最近有啥比赛能报名」且上下文是开发者/AI/大学生竞赛，也应触发。
  不触发：具体某场比赛的技术方案讨论、写参赛作品代码（那不是本 skill）。
---

# 黑客松雷达 hackathon-radar

**一句话**：不靠脆弱爬虫，靠 Claude 自适应读页 + 一份人工精选的源清单，扫出国内正在报名的黑客松，把「怎么报名」整理清楚，推到飞书和邮箱。

## 何时用
用户想知道"最近有什么黑客松/AI 大赛能报名"，或要一份定期的黑客松简报。用户手动喊一声就跑一轮。

## 目录约定
- 源清单：`sources.yaml`（同目录）—— 分层的国内黑客松信息源，皇冠资产
- 状态机：`scripts/radar.py` —— 去重/分类/归档，纯 stdlib
- 状态文件：`../state/seen.json`（相对仓库根）—— 已推过的活动，用于去重
- 归档：`../digests/YYYY-MM-DD.md` —— 每期简报存档
- 推送配置：`config.json`（同目录，可选）—— 飞书目标 chat/user id

> 当本 skill 被复制进 `~/.claude/skills/hackathon-radar/` 使用时，state/digests 落在该 skill 目录下即可；用 `radar.py --state <path>` 显式指定。

---

## 执行流程（跑一轮 = 6 步）

### Step 1 · 读源清单
Read `sources.yaml`。拿到三层源 + `watch_queries` + 已排除清单（别浪费时间去碰已排除的源）。

### Step 2 · 扫描发现（列表层）
目标：捞出"当前正在报名 / 即将开始"的黑客松候选。**默认只扫 tier 1 + watch_queries**（快、稳）。用户说"扫全一点/深扫"再加 tier 2。

- **tier 1（fetch: html）**：对每个源 `WebFetch` 其 `url`，让模型从列表里挑出**未截止**的黑客松/大赛条目，记下标题 + 详情页链接。忽略线下沙龙、纯算法刷榜（除非用户要）。
- **watch_queries**：逐条 `WebSearch`，捞清单外新开的临时黑客松（尤其企业/AI Agent 赛）。
- **tier 2（可选，fetch: spa）**：raw WebFetch 常拿不到字段。要覆盖天池/讯飞这类，两条路：
  - 优先：`WebSearch "<源名> 黑客松 2026 报名"` 迂回拿到具体活动落地页再抓；
  - 或：调用 `browser-cdp` skill 渲染后再读（重，用户明确要才上）。
- **tier 3（fetch: search）**：只跑其 `search_queries`，不轮询首页。

⚠️ **别编造**：只登记你真的在页面/搜索结果里看到的活动。拿不准是否在报名，进 Step 3 详情页确认，确认不了就标 `active: 存疑` 并在简报里注明"待核实"，不硬报。

### Step 3 · 详情富集（详情层）⭐最关键
列表页只有标题。对 Step 2 每个候选，`WebFetch` 其详情页，抽出这些字段（这是用户最在意的）：

| 字段 | 说明 |
|---|---|
| `title` | 活动全名 |
| `deadline` | **报名截止** `YYYY-MM-DD`（拿不到留 null，别猜） |
| `register` | **⭐报名方式**：官网表单链接 / 小程序 / 报名群 / 邮件报名——写清楚"点哪、怎么报" |
| `organizer` | 主办方 |
| `prize` | 奖金/奖池 |
| `tracks` | 赛题方向 |
| `url` | 详情/报名页链接（去重主键） |
| `source` | 源 id |

把所有候选写成 `candidates.json`（数组，字段见上）。

### Step 4 · 去重分类（脚本）
```bash
python skill/scripts/radar.py classify \
  --candidates <path>/candidates.json \
  --today <YYYY-MM-DD 今天> \
  --state <path>/state/seen.json
```
（写代码/跑命令前先确认 today 用真实今天日期。）脚本输出分好组的 JSON：
- `urgent` 报名 7 天内截止 🔥
- `new` 本期新发现 🆕
- `updated` 截止时间变了
- `ongoing` 已推过、持续开放
- `expired` 已截止（不进简报）

**只有 `urgent + new + updated` 值得推送**（`summary.digest_worthy`）。若为 0，告诉用户"本期无新增/临期黑客松"，可不推送（除非用户要完整清单）。

### Step 5 · 生成简报
用中文、全角标点（用户母语化 P0）。按下面结构渲染 Markdown：

```
🏁 黑客松雷达 · {今天日期}
本期新增 {new} 场 · 临近截止 {urgent} 场 · 持续开放 {ongoing} 场

━━ 🔥 即将截止（7 天内）━━
【活动全名】
· 主办：{organizer}　赛题：{tracks}
· 💰 {prize}
· ⏰ 报名截止：{deadline}（剩 {days_left} 天）
· 📝 报名：{register}
· 🔗 {url}

━━ 🆕 本期新增 ━━
（同上格式）

━━ 📅 持续开放 ━━
（可只列 活动名 + 截止 + 链接，精简）
```
每场必须把 **📝 报名** 写清楚——这是本 skill 的立身之本。没抓到报名方式的，写"报名方式待核实，见官网 {url}"。

### Step 6 · 推送 + 归档
按用户配置的渠道推（默认 **飞书 + 邮件** 双推）：

**邮件**（agently-cli，语法已验证）：
```bash
agently-cli message +send \
  --to olando@zencurtain.com \
  --subject "🏁 黑客松雷达 · {今天} · 新增{new}场/临期{urgent}场" \
  --body "<简报正文，纯文本或简单排版>"
```

**飞书**（lark-cli；目标 id 见 `config.json`）：
```bash
lark-cli im +messages-send --chat-id <config.lark_target.id> --markdown "<简报 markdown>"
# 或发给自己： --user-id <own open_id>
```
- 若 `config.json` 无 `lark_target`：用 `lark-cli im +chat-search --query "<群名>"` 或 `lark-cli im +chat-list` 帮用户找到 chat_id，问用户推到哪，存进 config.json。
- 飞书 markdown 里把报名链接放显眼位置。复杂排版可考虑 post 卡片，但 markdown 足够日用。

**归档**：把简报正文写到 `../digests/{今天}.md`。（`radar.py classify` 已自动更新 seen.json 的 last_pushed。）

---

## 常见指令
- 「扫一下黑客松」→ 默认 tier1 + watch，跑完六步双推。
- 「深扫 / 扫全一点」→ 加 tier 2（含 browser-cdp 渲染 SPA 源）。
- 「只看不推 / 预演」→ Step 4 加 `--dry-run`，Step 6 跳过，只在对话里给简报。
- 「只推邮件 / 只推飞书」→ Step 6 只走一个渠道。
- 「加个源 xxx」→ 编辑 `sources.yaml`，注明 tier/fetch/detail_hint，鼓励用户 PR 回上游。

## 铁律
1. **不编造活动**：只报真在页面/搜索里看到的；报名字段拿不到就标"待核实"，不猜。
2. **报名方式是核心**：每场都要回答"怎么报名"。
3. **去重靠脚本**：不靠肉眼比对 seen.json，一律走 `radar.py`。
4. **日期显式传**：`--today` 用真实今天，别依赖脚本默认时钟，保证可复现。
5. **已排除的源别碰**（见 sources.yaml `excluded`），省时间。
