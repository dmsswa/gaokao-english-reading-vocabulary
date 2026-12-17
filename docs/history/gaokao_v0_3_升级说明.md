# 高考英语阅读语料库 v0.3：升级说明

## 1. 本次实际完成

基于用户提供的 `gaokao_reading_v0_2.sqlite` 创建了独立的 `gaokao_reading_v0_3.sqlite`。没有覆盖 v0.2。

已完成：
- 复制并保留 v0.2 全部原始表和记录；另将原始 `metadata` 完整快照保存为 `metadata_v0_2`。
- 新增语言分析运行记录、词元/词性/依存分析结果表、词元统计表、参考语料元数据表、参考词频表、参考语料比较表、题目人工标注表；原始元数据另存为 `metadata_v0_2`。
- 记录 BNC 书面语、书面信息类、书面文学类三个候选参考子语料的公开规模与来源信息。
- 生成100条随机词汇出现实例的人工核验样本。
- 生成参考语料频率数据导入模板。

数据库检查：
- 23张项目数据表（另有 SQLite 自动维护的 `sqlite_sequence`），6个视图。
- `PRAGMA integrity_check`：`ok`
- `PRAGMA foreign_key_check`：0条异常
- v0.2 原始表逐行内容核对：全部一致
- v0.2 原始 `metadata` 快照核对：21个键值全部一致

## 2. 重要限制：当前 v0.3 是“结构升级版”，不是“词元标注完成版”

当前执行环境安装了 spaCy 3.8.11，但没有安装 `en_core_web_sm` 训练模型；运行环境无法访问外网，因此本次没有下载模型。

所以：
- `occurrence_analyses` 当前为空；
- `lexical_metrics` 当前为空；
- 数据库中保留的 `token_annotations` 仍是 v0.2 的 TextBlob 规则/词典式标注；
- `form_stems` 仍是 NLTK Snowball 词干，不能当作 lemma；
- 没有生成新的依存句法结果；
- BNC 参考语料只登记了元数据，没有导入词频数据，也没有计算高考/BNC 频率比。

这是一项明确的限制，不应把当前 v0.3 介绍成已经完成词元化。

## 3. 为什么选择 spaCy

拟使用 `en_core_web_sm`，其官方模型说明包含词性标注、依存句法分析和词元化组件。它是通用网络书面英语模型，不是专门针对高考文本训练的模型；因此必须抽查准确性。

安装（Windows PowerShell 或命令提示符）：

```bash
python -m pip install "spacy>=3.8,<3.9"
python -m spacy download en_core_web_sm
```

安装后，从 v0.2 原始数据库重新生成完整分析版 v0.3：

```bash
python gaokao_upgrade_v0_3.py --source gaokao_reading_v0_2.sqlite --output gaokao_reading_v0_3.sqlite --run-analysis
```

如果输出文件已存在，增加 `--overwrite`。脚本会重新从 v0.2 复制，不会在原库上覆盖写入。

## 4. 词元与词性怎样处理

每一条原始词汇出现记录都尝试与 spaCy 的 token 对齐：

- `exact_single_token`：原始词汇范围与一个 spaCy token 完全对齐，才写入 lemma、POS、依存关系。
- `multi_token_span`：原始词汇在 spaCy 中被拆成多个 token，不猜测合并词元，保留空值并记录状态。
- `unaligned`：无法严格对齐，保留空值。
- `offset_mismatch`：数据库字符位置与原文不一致，保留空值并记录状态。

因此，缩写、所有格、连字符词等可能不会进入词元统计。后续可针对高频错配类型单独修订，但不应静默猜测。

## 5. 新增表的作用

| 表 | 用途 |
|---|---|
| `analysis_runs` | 记录工具、模型版本、运行时间和状态 |
| `segment_analyses` | 记录旧句段被模型处理后的基本情况；句段类型仍未人工确认 |
| `occurrence_analyses` | 保存每次词汇出现的 lemma、词性、依存标签及对齐状态 |
| `lexical_metrics` | 按词形/词元、词性和语料范围重新统计 |
| `reference_corpora` | 记录外部参考语料的名称、版本、子语料、规模和许可 |
| `reference_lexemes` | 保存导入的外部词频 |
| `reference_comparisons` | 保存口径一致时计算的频率比 |
| `question_annotations` | 供人工标注题型和原文证据位置使用 |

## 6. BNC 对照语料选择

当前登记了三个候选子语料：

| 候选子语料 | 词数 | 计划用途 |
|---|---:|---|
| BNC1994 Written Informative | 71,230,923 | 信息类文章的主要对照候选 |
| BNC1994 Written Imaginative | 18,439,114 | 叙事/文学类文本的敏感性对照 |
| BNC1994 Written All | 89,670,037 | 综合书面英语对照 |

这些规模来自 UCREL 公布的 BNC 子语料文件清单。BNC 频率列表页面说明列表按词性区分，并采用 CC BY-SA 2.0 UK 许可。

但在导入前仍须确认：下载的频率表是否确实对应所选子语料、条目是词形还是词元、频数的分母是否与子语料规模一致。当前数据库没有导入任何 BNC 词频，不能据此得出高考词汇相对频率结论。BNC1994 也较早，适合作为初始参照，不是现代英语的完美代表。

参考：
- https://ucrel.lancs.ac.uk/bncfreq/
- https://ucrel.lancs.ac.uk/bncfreq/files.html
- https://spacy.io/models/en/
- https://spacy.io/usage/models/

## 7. 外部参考词频导入格式

`bnc_reference_import_template.csv` 是规范化导入模板，至少需要：
- `term`：词形或词元，必须与 `--reference-unit` 一致；
- `pos_coarse`：统一词性标签，如 `NOUN`、`VERB`、`ADJ`、`ADV`；
- `raw_frequency`：该词在所选参考子语料中的原始频数；
- `raw_pos_tag`、`rank`：可选，保留原始词性标签和排名。

导入时必须明确子语料总词数，不能把词频表中所有词条频数相加当成语料总词数。示例命令（仅在确认文件确实是 BNC 书面信息类词频表、频数单位及分母一致后使用）：

```bash
python gaokao_upgrade_v0_3.py \
  --source gaokao_reading_v0_2.sqlite \
  --output gaokao_reading_v0_3.sqlite \
  --run-analysis \
  --reference-csv bnc_reference_import_template.csv \
  --reference-id BNC1994_WRITTEN_INFORMATIVE \
  --reference-unit form \
  --reference-tokens 71230923 \
  --reference-subcorpus "written informative" \
  --overwrite
```

这里的 `form` 只是示例。若下载列表是 lemma，必须改为 `lemma`。不要为了让数据导入成功而猜测词汇单位或词性映射。

## 8. 100条人工核验样本

`gaokao_v0_3_manual_validation_sample_100.csv` 从118篇默认候选文章的词汇出现记录中随机抽取100条，固定随机种子 `20261214`。文件包含原始词形、旧词干、旧 TextBlob 词性和上下文，预留人工词元、词性和备注列。

建议抽查：
- lemma 是否正确；
- POS 是否符合当前语境；
- 词形被拆分时是否合理；
- 原文 OCR 错误是否导致模型误判。

该样本用于估计自动标注的 token-level 准确性，不代表对所有词类、所有文章类型都具有同样准确率。

## 9. 下一步顺序

1. 在有网络的本地环境安装 spaCy 英语模型，运行完整标注。
2. 检查对齐状态比例，并核验100条人工样本。
3. 根据人工核验结果决定是否调整对齐规则或模型。
4. 下载并确认 BNC 对应子语料频率表，转换成 `bnc_reference_import_template.csv` 的格式。
5. 在同一词汇单位（form 对 form，lemma 对 lemma）及相同词性口径下比较频率。
6. 最后再判断 WordNet 是否能增加有用信息。

## 10. 不应作出的推断

- 词频高不等于学习价值高。
- IDF 高不等于词汇难。
- 词元归并不等于词义消歧。
- 依存句法标签不等于学生实际理解难度。
- 高考与 BNC 的频率差异不等于教学优先级。
- 题目与文章关联不等于已经找到答案证据句。

**项目原则：先保证数据单位和比较口径可靠，再解释语言特征；学习价值必须由学生阅读表现验证。**
