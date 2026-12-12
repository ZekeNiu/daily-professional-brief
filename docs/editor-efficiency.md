# 每日专业资讯简报：持续增量、预算化流程（2026-12-12）
原专业范围、证据标准、双栏目、日期窗口、网页交互和邮件内容保留。历史记录与来源数据不删除。无模型API新费用。

## 必须遵守的执行预算
- 一次检查当天两栏、发布状态、Gmail已发送主题；只补缺失环节。不要启动新一轮完整工作以修复一个环节。
- 一切 JSON 读取、合并、比对、提交、邮件发送通过工具代码处理，模型只接收必要字段/统计/异常；不输出完整历史、observations、trends、manual-signals、HTML、提交diff或大工具响应。每次工具代码输出建议 <= 12,000 字符，超出按领域或阶段拆分；每阶段仅读取一次相同数据，必要复查除外。避免历史对话检索。
- 检索先用来源清单、采集结果和小批量搜索，正常每领域每栏最多两轮发现检索；原始来源核验不受这条发现轮次限制。出现重要事件、证据冲突、覆盖缺失时允许一次有明确理由的补充轮次。检索不足必须如实报告，不补造内容。
- 同一步骤失败只重试一次，仍失败则按实际状态保留可恢复交付。无意义轮询、循环刷新、整库拉取禁止。工具调用结果没有 Token 遥测，不把字符量等同于 Token。

## 候选、去重与状态
- data/social/editor/status.json：采集时间、覆盖及队列统计；history.json：30天两栏标题、规范URL、DOI/PMID/arXiv。用代码按标识符/规范URL匹配，只有歧义才返回相似标题及相关历史正文。
- data/social/editor/{sport,health,ai}-queue.json：按作者轮换的短标题队列（18/18/24），对应 -deferred.json 保留其余候选。必要时按标题与专业方向筛查延迟队列；不因预算机械放弃重要事件。原始完整候选在各领域 .json，仅按需提取相关行。状态缓存并不表示已核验。
- 对确实阅读/筛选过的候选，用工具代码按 canonical URL 合并 data/social/editor/review-state.json；值为 {"version":"原样复制review_version","status":"not_selected|defer|reported","reviewed_on":"北京时间真实日期","revisit_on":"真实日期+7天（defer为+1天）","reason":"具体简短依据"}。版本变化或复查日到达自动重新进入队列，绝不将未读候选批量标记为已审。仅按需输出新增状态与数量，原文件程序合并，不重写至模型。重复报道仍按重大新结果例外处理。
- data/social/editor/journal-collection.json：现有社媒采集工作流自动调用 Europe PMC 免费公开接口，覆盖训练、运动生理、运动控制、生物力学、监控、康复、伤病和健康。仅候选元数据，必须主动核验原始文献；各查询返回上限35，记录实际覆盖/错误，不代表全面检索。按主题和日期使用短标题候选，优先有价值的研究。缺失、过时或接口失败时按原方式补充；AI产品、中文、指南、技术行业和其他来源仍按原标准主动扫描。无新增模型API或付费服务。

## 趋势：永久继承有效归类，不再定期全量重算
1. 在最新main的 draft/brief-YYYY-MM-DD 分支一次写入当天两栏、核查元数据和新增review-state，触发 Prepare AI topic input。实际具备本地完整仓库时可运行 scripts/prepare_topic_input.py。不能绕过准备/校验。
2. 读取 data/topic-input/DATE.json 小型清单（每栏 mode、delta_count、total_records、source_fingerprint、previous_topics 简目、affected_topics）。按领域读 DATE-journal-sport-delta.json 等增量；超长时用工具代码先取标题、ID并按需要读取详细字段。历史未归组与已继承组分别在 DATE-journal-sport-history.json、DATE-journal-sport-baseline.json；完整领域记录 DATE-journal-sport.json，只有针对具体主题/ID才读。social / health / ai 同理。不存在可信上一期基线才进入 recovery，仍按领域处理，不默认读全量文件。未变动记录自动继承归属；来源列表变化只重算统计，引用失效则不继承旧摘要。
3. AI每天仅判断新增、实质修改或确实值得重审的议题，新增/复活每栏每领域最多2个，每栏合计新增/修订最多18个。允许保留原有效议题；不人为生成大量两三条的微主题，不将所有记录强行归类。历史失效组可按新证据重新建立，不必须当天全部重审。每个组至少两条不同原始内容。未分组记录仍在网页其他内容完整可查。保留旧议题ID、30/14天日期窗口、所有图表计算与校验。没有新趋势可提交空topics，不伪造。
4. 写入同一草稿 data/topic-input/DATE-decisions.json，{"version":1,"date":"DATE","generated_at":"真实含时区时间","channels":{"journal":{"source_fingerprint":"复制","topics":[],"remove_topic_ids":[]},"social":{"source_fingerprint":"复制","topics":[],"remove_topic_ids":[]}}}。topics元素仍采用原id/domain/label/summary/confidence/confidence_reason/item_ids/summary_refs结构；增量只给新增/完整替换及删除，迁移需同时调整旧组。必须定向读取涉及的旧组、成员和引用，不凭标题编造事实。不要生成全量未归组ID。第二次Prepare生成DATE-analysis.json和两种邮件HTML；程序计算未归组，并调用原生产验证器。失败只修具体原因一次，不转为人工全量拼装。
5. 用工具代码直接读取生成的analysis，连同当日两栏、核查元数据、review-state一次提交最新main，保留并发修改。不能复制草稿数据目录或手工改写latest/archive/trends。检查Pages成功及两栏日期、指纹、链接；只输出状态，不打印全量文件。真实编辑截止时间不得晚于实际运行时刻。
6. 用草稿 DATE-email.html（网站发布成功）或 DATE-email-no-site.html（失败）直接通过工具代码传入Gmail，主题日期检查幂等。邮件从同一数据渲染，不再创作。草稿缺失时只重建邮件，不重跑资讯任务。ChatGPT仅推送主要结论、条数、链接及真实异常，避免再输出完整简报。报告本次各阶段候选数、核验数、检索轮次、delta数、继承/修订组数、重试次数和邮件/发布状态（能确认才报告）。

## 邮件断点恢复
Pages 校验后同时生成 data/social/editor/email-latest.json 和两版 email-latest.html / email-latest-no-site.html。若日期匹配，可直接读取对应正文发送，不必恢复草稿或重新生成简报。必须按实际部署状态选版本。历史日期只定向渲染对应双栏。
