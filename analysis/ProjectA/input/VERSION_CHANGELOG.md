> 历史研究记录。文件路径、原文功能与测试状态描述当时的本地环境。公开范围以根目录说明为准。

# 版本变更记录

## v0.1.1

- 更正排除记录：1,123改为1,098（663条multi_token_span + 435条partial_token）。
- 核实118篇目标原文、标准化文本和预标注文件均可由数据库逐篇重建。
- 补充surface→lemma→POS映射，明确v0.4词表是lemma+POS而非表层词形表。
- 增加1,098条未对齐记录审计、22条词元差异审计和数据库SHA-256。
- 复原目标词形提取规则，并逐篇验证32,618个跨度零遗漏、零额外。
- 明确MASC参考语料使用token.tag_、相同词形提取和spaCy严格对齐政策。
- 明确Kitconc text-dispersion的KEYNESS与LOG-RATIO含义。
- 增加候选词DP/Juilland's D分布诊断。
- 保留原任务文件作为历史档案；当前执行依据仅为CODEX_TASK.md。
