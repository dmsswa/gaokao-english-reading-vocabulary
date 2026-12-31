# 公开数据库

解压 [sqlite/public.sqlite.zip](sqlite/public.sqlite.zip) 得到 `public.sqlite`。从独立 Release 下载的 ZIP 还附带 `DATA_LICENSES.md`、`THIRD_PARTY_NOTICES.md`；仓库内的数据库 ZIP 应与仓库根目录这两份文件一起保留。请在独立目录打开。公开库有 42 张业务表，使用 SQLite 3.49.1 生成。它是从空文件按字段写入的研究副本，不含原库删除页。可直接用 SQLite 浏览器或 Python 标准库查询。

- [原始对象清单](schema/source_objects.csv)记录各表或视图的原始行数、列、处理决定。[原始 DDL](schema/original.sql)仅说明历史结构，不含数据。
- [公开字段表](schema/public_columns.csv)列出实际表名、列、类型、行数和主键顺序。[公开 DDL](schema/public.sql)可用于检查结构。
- `metadata`、`analysis_runs`、`reference_corpora` 和 `reference_import_audit` 记录处理口径、版本、来源与频表导入摘要。`sqlite_sequence` 属于 SQLite 内部对象，不计入业务表。

## 字段与口径

| 表或字段 | 含义 |
|---|---|
| `papers`、`passages`、`quality_flags` | 试卷年份、卷别、文章编号、标签、质量状态和计数。保留历史 124 篇的元信息，6 篇隔离。网页范围以 `v05_target_manifest` 的 118 篇为准。 |
| `word_stats*`、`form_stems`、`vocabulary_metrics` | 词形、词干、频次与篇章分布。旧词 ID 去除，词干改按拼写连接。旧 TextBlob 对照列删除。 |
| `lexical_metrics`、`spacy_mapping` | 指定分析批次与范围的词形或词元统计，以及按拼写、词元、词性、形态、依存类型与对齐状态分组的频数。去掉依存中心词和位置。 |
| `sentence_features`、`segment_analyses` | 按特征组合计数。records 表示相同特征的记录数，不能按行号定位句子。 |
| `reference_lexemes`、`reference_lexeme_statistics` | BNC 参考键、原词性、频率基础、原表行与分布值。reference_id、term、词性等需联合使用，原表一键可多行。 |
| `reference_comparisons`、`reference_comparison_yearly`、`reference_comparison_stability` | 对照、年度分解与去一年敏感性。ratio 是频率比，log2 是以 2 为底的对数。loo 表示逐年剔除。 |
| `v05_form_lemma_map` | mapping_id 是公开版新编号，按词形、词元、词性与异读排序。不能直接连接旧位置表。 |
| `v05_article_counts` | 以 mapping_id、文章编号、实际拼写分组的次数。没有句号索引、词序、字符偏移、原始位置编号或原文。 |
| `v05_vocabulary_lemma`、`v05_vocabulary_form` | word 为当前单位，pos 为词性。freq、docs、years 分别为次数、篇数、年份数。mappings 等多值列用 竖线 分隔，严谨匹配须逐键连接。 |
| `v05_family_match`、`v05_cefrj_match` | band_K 为千词级别。CEFR、Coreinventory1、Coreinventory2、Threshold 为分级、上位项、下位项和概念。无匹配保留空值。 |
| `v05_topic_*`、`v05_article_topics` | 主题汇总、词条、文章关系。topic_id 在公开版按字段、父标签、标签重排。一个词可属于多个主题，不宜跨主题直接加总。 |
| `v05_*keywords*`、`v05_coverage_comparison`、`v05_candidates` | 词频 LL 与篇章 TD 的有方向似然比统计。target_pm 与 masc_pm 为每百万词频率，log_ratio 为频率比的二进制对数。prior_signal 为既有研究标记。 |

## 查询示例

```sql
SELECT word, pos, freq, docs, masc_docs, LL, TD
FROM v05_candidates ORDER BY docs DESC, word LIMIT 20;

SELECT t.year, c.article_id, c.surface, sum(c.freq) AS hits
FROM v05_article_counts c
JOIN v05_form_lemma_map m USING (mapping_id)
JOIN v05_target_manifest t ON t.passage_id=c.article_id
WHERE m.lemma='researcher' AND m.pos='NOUN'
GROUP BY t.year, c.article_id, c.surface ORDER BY 1,2,3;
```

查询第二套分类时应先按 mapping_id 去重，避免多词族与多标签联接造成次数膨胀。公开库集中收录 v0.5 与原库投影，外围敏感性分析和历史筛选表另见 [数据目录](../data/inventory.csv)。[许可](../DATA_LICENSES.md)按来源生效。
