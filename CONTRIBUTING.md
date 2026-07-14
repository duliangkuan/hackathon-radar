# 贡献指南

这个项目的核心资产是 [`skill/sources.yaml`](skill/sources.yaml) —— 一份分层的国内黑客松信息源清单。**信息源会变、会新增、会失效，项目的生命力全靠社区一起维护这份清单。**

## 我能贡献什么

### 1. 新增一个信息源
发现了 `sources.yaml` 里没有的国内黑客松 / 开发者大赛 / AI 应用赛信息源？提 PR 加进去。请填清楚：

```yaml
- id: your-source-id          # 唯一英文 id
  name: 源的中文名
  url: https://...            # 活动列表页/聚合页 URL（不是首页）
  tier: 1                     # 1=纯HTML好抓 / 2=需渲染或字段不全 / 3=只能关键词搜
  fetch: html                 # html / spa / search
  category: [AI, 应用]
  active: high                # high / mid / annual / seasonal
  detail_hint: "列表能拿到什么、什么字段要进详情页"
  notes: "补充说明，比如反爬、季节性等"
```

**请先实际打开 URL 确认页面真实存在、结构大致如你所填**（tier 判断依据是实测，不是印象）。

### 2. 修正 / 标记失效源
某个源停更了、改版了、开始反爬了？提 PR 更新它的 `tier` / `notes`，或移到 `excluded` 段并注明原因。

### 3. 改进 skill 逻辑
`skill/SKILL.md`（扫描/富集/渲染流程）或 `skill/scripts/radar.py`（去重/分类）的改进也欢迎。

## 铁律
- **不编造信息源**：只加你真的验证过存在的源。
- **报名方式是核心**：新增源时说明能不能拿到「报名入口 / 截止时间」。
- **已排除的源**（见 `sources.yaml` 的 `excluded` 段）除非情况变了，别重复提。

## 提 PR
1. Fork
2. 改 `sources.yaml` / 相关文件
3. PR 描述里说明：源叫什么、你怎么验证的、tier 依据

谢谢你让这份雷达更准。🛰️
