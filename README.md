# 🏁 hackathon-radar · 黑客松雷达

> 国内首个「黑客松 / AI 大赛」每日聚合推送开源工具。不靠脆弱爬虫，靠 AI 自适应读页 + 一份社区精选的信息源清单，扫出**正在报名**的黑客松，把「**怎么报名**」整理清楚，推到**飞书 + 邮箱**。

<p align="center">
  <a href="#">中国黑客松</a> ·
  <a href="#">AI 大赛聚合</a> ·
  <a href="#">每日推送</a> ·
  <a href="#">飞书 / 邮件</a> ·
  <a href="#">Claude Code Skill</a>
</p>

---

## 为什么做这个

调研了一圈 GitHub（2026-07）：**「国内黑客松 + 每日推送 + 开源」这个赛道是真空白**。
- 海外有一堆 hackathon bot，但都抓 Devpost / MLH / Devfolio（印度平台居多），推 Discord / Telegram —— 国内用户完全用不上，而且最大的多源聚合项目也就 20+ star。
- 相邻赛道的成功范式是 [`ccf-deadlines`](https://github.com/ccfddl/ccf-deadlines)（9.2k★）：**人工精选数据源 + 多端分发（尤其微信生态）**。

国内黑客松信息散落在几十个碎片化站点，主流大站还全是 JS 动态渲染 + 反爬，靠人肉刷根本刷不过来。这就是 hackathon-radar 要解决的。

## 核心设计：为什么不是"又一个爬虫"

国内活动页形态碎、反爬多，**纯爬虫维护成本高且极易断更**（GitHub 上那些"某国黑客松聚合器"基本都是 0 star、1 commit 就死了）。

hackathon-radar 是一个 **Claude Code Skill** —— 让 AI 在运行时自适应读页、跨源交叉核实，天然绕开脆弱爬虫。人只维护一份**分层的信息源清单**（`sources.yaml`），这份清单才是项目的核心资产，欢迎社区 PR。

## 架构

```mermaid
flowchart LR
    A[sources.yaml<br/>分层信息源清单<br/>社区可 PR] --> B

    subgraph SCAN[Step 1-2 · 扫描发现]
        B[tier-1 纯 HTML 源<br/>WebFetch 列表页]
        C[watch_queries<br/>WebSearch 补新鲜度]
        D[tier-2/3 源<br/>渲染 / 关键词触发]
    end

    B --> E[Step 3 · 详情富集<br/>WebFetch 详情页<br/>⭐抽报名方式/截止/奖金]
    C --> E
    D --> E

    E --> F[Step 4 · radar.py<br/>去重 / 分类 / 归档<br/>seen.json]
    F --> G[Step 5 · 渲染中文简报<br/>紧急/新增/持续开放]
    G --> H1[飞书<br/>lark-cli]
    G --> H2[邮件<br/>agently-cli]
    G --> H3[归档<br/>digests/*.md]
```

**关键判断**：列表页只有标题，「报名截止 / 报名入口 / 奖金」几乎都要点进详情页——所以扫描是**"列表发现 + 详情二次抓取"两级结构**。报名方式聚合是本工具的立身之本。

## 快速开始

本项目是一个 Claude Code Skill。把 `skill/` 目录放进你的 skills 目录即可：

```bash
git clone https://github.com/duliangkuan/hackathon-radar.git
cp -r hackathon-radar/skill ~/.claude/skills/hackathon-radar
```

然后在 Claude Code 里直接说：

```
扫一下黑客松
```

Claude 会跑完六步：读源清单 → 扫描 → 详情富集 → 去重分类 → 渲染简报 → 推送飞书+邮件+归档。

### 常用指令

| 说法 | 行为 |
|---|---|
| 「扫一下黑客松」 | 默认扫 tier-1 + 关键词，跑完双推 |
| 「深扫 / 扫全一点」 | 加 tier-2（含渲染 SPA 源） |
| 「只看不推 / 预演」 | 只在对话里给简报，不推送 |
| 「只推邮件 / 只推飞书」 | 单渠道 |
| 「加个源 xxx」 | 编辑 `sources.yaml`，欢迎 PR 回上游 |

### 配置

编辑 `skill/config.json`：推送渠道、邮箱、飞书目标 chat/user id、紧急天数阈值。

### 定时（可选）

skill 默认手动跑。想每天自动跑，用 Claude Code 的 `/schedule` 或系统定时任务，定时喊一句「扫一下黑客松」即可。

## 信息源现状（2026-07 实测）

- 🥇 **一级源**（纯 HTML 可抓、字段较全）：DataFountain、华为云开发者大赛、火山引擎开发者活动、挑战杯、AdventureX
- 🥈 **二级源**（需渲染 / 触发式）：阿里天池、讯飞开放平台、CompeteHub、和鲸、中国软件杯
- 🥉 **三级源**（关键词搜索触发）：稀土掘金、活动行、互联网+ 大赛

详见 [`skill/sources.yaml`](skill/sources.yaml)，含每个源的抓取方式、活跃度、字段完整度和已排除清单。

## 贡献

信息源会变、会新增、会失效。**这个项目的生命力在于社区一起维护 `sources.yaml`**。发现新的国内黑客松源、或某个源失效了，欢迎提 PR / Issue。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## License

[MIT](LICENSE) © 风云

---

## 关于作者

独立开发者「风云」，做 AI 内容系统与开发者工具。如果这个项目帮到你，欢迎扫码交流 / 赞赏支持 / 关注公众号。

| 加我微信 | 请我喝咖啡 | 公众号 | 交流群 |
|:---:|:---:|:---:|:---:|
| <img src="assets/wechat_personal_qr.png" width="160"> | <img src="assets/wechat_reward_qr.png" width="160"> | <img src="assets/wechat_official_qr.png" width="160"> | <img src="assets/wechat_group_qr.png" width="160"> |
