# 每日简报低消耗工作流（2026-12-11）

既有双栏目、专业范围、证据判断、正文结构、统计定义、30/14天趋势窗口和发布校验均保留。禁止以减少专业覆盖或降低来源核验质量换取节省。仅缩减重复的模型输入、输出和机械处理。

## 选题与去重
- 先查两栏 latest、当日文件和已发送邮件，完整则跳过相应阶段，不重复发送。完整文件可用工具代码只提取日期、条数、状态；不打印整份 JSON。
- 日常使用 data/social/editor/status.json（采集状态）和 history.json（30天两栏标题、日期、规范URL、DOI/PMID/arXiv 索引），无需读取历史全文。用代码比较标识符、URL，语义歧义才读取相关旧条目。共享更新日志 URL 或已报作品的新关键结果不得机械排除。索引过旧、缺失或有歧义时按实际需要回查原始归档。
- 三个领域的 sport.json、health.json、ai.json 给出紧凑新候选、此前报道候选和排除记录。优先新候选；旧候选仅查确有新触发或实质更新者。date_verified 不等于事实核验。仍按原要求主动检索英文/中文、社媒原帖、独立证据；不要把订阅候选当成完整互联网覆盖。原始 collection.json、来源配置、核查记录可定向回查，不默认整体输出。
- 运行 scripts/build_social.py 或 scripts/sync_briefs.py 自动更新索引与候选；现有采集和 Pages 工作流均调用相关脚本。采集时间与索引覆盖按 status/history 实际值报告。

## 动态趋势增量分析
1. 当日双栏 JSON 和新增核查元数据写到最新 main 的 draft/brief-YYYY-MM-DD 分支，现有 Prepare AI topic input 工作流生成 data/topic-input/DATE.json；有本地环境可运行 python3 scripts/prepare_topic_input.py --date DATE --output /tmp/brief-topic-input.json。
2. DATE.json 的 channels 含 mode、total_records、records（全量模式全部；增量模式新增/修改、失去有效摘要引用的历史成员）、previous_topics（全量模式仅参考；增量模式是有效可继承组）、historical_unassigned（旧未归组标题索引）、source_fingerprint。全量首次及每七天重构一次；缺失/不可信的上一期指纹自动回退全量。过期成员自动剔除，不做模型判断。
3. 增量时仅详细阅读 records 和需改动的旧组；浏览旧未归组标题索引发现潜在跨日议题，按需读取 DATE-journal-sport.json 等对应领域的完整记录。DATE-full.json 仅用于全量或故障回退。不能因为旧记录未分组就忽略新证据；新议题可纳入相关历史记录。新增内容和到期变化均可能改变议题；改动摘要需重新核实至少两条不同原始来源。保留仍有依据的旧议题、稳定ID和摘要，周期全量时重新审视而非照抄。
4. AI 写 data/topic-input/DATE-decisions.json（在同一 draft 分支），格式：
   {"version":1,"date":"YYYY-MM-DD","generated_at":"真实含时区时间","channels":{"journal":{"source_fingerprint":"原样复制","topics":[],"remove_topic_ids":[]},"social":{"source_fingerprint":"原样复制","topics":[],"remove_topic_ids":[]}}}
   topics 元素仍按 docs/ai-trend-topics.md 的 id/domain/label/summary/confidence/confidence_reason/item_ids/summary_refs 结构。增量时只写新增或需完整替换的组；删除完整旧组时列 remove_topic_ids；成员迁移需同时替换其旧组（或删除旧组）。全量模式提供所有新组，remove_topic_ids 为空。不可把未经阅读的内容编造为摘要。未归组由程序计算，不需要 AI 重写数百个 ID。
5. 草稿分支下一次 Prepare 工作流自动生成 DATE-analysis.json，调用原生产验证器验证窗口、指纹、ID唯一、引用、成员完整性。只把该生成文件内容复制到 main 的 data/topic-analysis/DATE.json，连同当日两栏及核查元数据一次提交。不要复制草稿生成文件、HTML或过时树到 main。工作流失败时查看具体错误、修正决定或按完整原流程回退，绝不降低验证标准。
6. 完成 Pages 部署并验证两栏日期、链接和趋势。无需每次将全部 archive、trends 或 HTML返回模型：用工具代码提取状态、指纹、日期和链接。历史日期仍使用自己的快照。

## 邮件
草稿工作流自动由当天两栏 JSON 生成 DATE-email.html 与 DATE-email-no-site.html（失败部署时使用无站点链接版）。内容采用固定专业HTML模板、当天事实与判断完全一致、保留总览/速览/详文/来源/置信度/专业判断。Gmail发送前检查当日已发送主题，确认无重复，使用工具代码在同一调用中读取草稿 HTML 并直接传递给 Gmail send_email 的 body（content_type=text/html），不要把整份 HTML 打印到对话或让模型重新创作。仅在站点验证成功后使用含站点链接版。若只补发邮件而草稿不存在，按脚本重新生成；实在无法执行脚本再用当天JSON渲染一次。不要重跑整个资讯检索。
