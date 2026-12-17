> 历史研究记录。文件路径、原文功能与测试状态描述当时的本地环境。公开范围以根目录说明为准。

# 方法、文件索引与复现记录

## 已执行范围

2026-12-16，Windows 11，64 位 Python 3.12.10 独立 venv。按输入包 CODEX_TASK.md 执行，沿用前期审查结论。旧实验的参考语料使用不同词形提取方式，不能复用其得分。本轮以 v0.1.1 预标注文件为准，未重跑目标 spaCy，未操作数据库和网页。旧结果只用于核对历史名单。输入包及原文仅供本地使用。

- **已安装** Kitconc 4.1.1，来自本地缓存的 PyPI wheel。依赖从既有同版本 Windows Python 3.12 环境复制到独立环境，模型来自 Explosion 的 3.8.0 wheel。安装时修复了依赖复制遗漏的 pipeline 目录，随后 pip check 通过。环境和原始文件摘要见 run_environment.txt。
- **已测试** smoke.log 记录 2 篇 5 词与 3 篇 6 词的微型测试。逐文件检查词序和 Penn 标签，验证两种关键词值、词频、覆盖及分布字段。微测只为容纳小样本把两个最小值改为 1。
- **已运行并适配** full.log 记录 tagged=True 导入和两种分析。118 篇、31,520 词、1,894 行与任务书一致。目标排除 663 个多 Token 跨度、435 个部分对齐记录，合计 1,098，见 alignment_excluded_audit.csv 和 excluded_forms.csv。
- **已验证** 两表分别逐行与 SciPy 四格表 G²、独立标准化频率比和词序计数核对，按 Kitconc 的 2 位和 4 位输出精度验证。validation.log 核对年度、篇序、卷别、体裁回加、语境、映射、留出和统计分母。词元审计 22 处均保留。未逐条人工确认全部用法，未重新做来源真实性审查。

## 原始来源与处理

1. input.zip 为原 gaokao_keyness_pilot_input_v0_1_1.zip 的逐字节副本。SHA-256 为 69074eacc5cbf3fef2dd09dbd0ef4fc01ae07ca237712b89a41f5e2a707d39da。原文、规范化文本、预标注文本、任务书和完整映射均在包中。
2. [American National Corpus 项目 MASC](https://anc.org/data/masc/) 的 [500K data only](https://anc.org/data/masc/downloads/data-download/)，[原始发布文件](https://github.com/nancyide/anc-website/releases/download/datasets-2026-09-25/masc_500k_texts.zip)，release datasets-2026-09-25。2026-12-16 12:10 UTC 下载，1,351,682 字节，SHA-256 为 0c3f1fd3314ee5ec09830d6f6b217c19a6899d1cabd22c42264578c3348b2d01。按 [CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/) 署名。附原包和本次清理、标注、切分后的衍生文件。没有使用其他口语或排除体裁。
3. [Nation BNC/COCA Level 6，EAP Foundation v2.0.0](https://www.eapfoundation.com/vocab/general/bnccoca/) 使用 Excel 版。按小写词形直接匹配列出的头词和成员，保留一对多及未匹配。member 仅表示列入同族，未强行判断屈折或派生。词表原件不随包再分发，download.py 提供下载及哈希核对。history73.csv 是前期以 v1 重建的历史名单，仅取其 lemma 标识，未用其中等级替代 v2。history304.csv 只用于核对旧键，不使用旧得分。
4. MASC 的 12 类书面材料实际读到 255 个源文件。输入包的代码提供中文括号屏蔽和正则，未给出全部原库标点及装饰字符替换表。本轮用等长替换统一弯引号、屏蔽常见装饰符和邮件头样式行，保留位置。详见 reference.py，无法声称所有清洗细节与原库逐字符相同。正则取得 297,025 项，spaCy 3.8.11 / en_core_web_sm 3.8.0，严格 char_span 且长度为 1，使用 tag_。285,497 项保留，严格率 96.12%，目标为 96.63%。6,301 项跨多个 Token，5,227 项部分对齐，词形含斜杠 0 项。masc_exclusions.csv 可复核。
5. 每源内按约 282.5 词均分，确保余段可落入 180—360 词，优先句末。71 个短源单列在 masc_short_excluded，不进主分析。余下 184 个源形成 1,000 段，182—357 词，中位 281，4 个段尾处于句中。masc_tagged 为正式输入。masc_reference_manifest.csv 中 start、end 是严格词序位置，char_start、char_end 是原始解码字符边界，均从 0 开始、右端不含。seq 从 1 开始。masc_sources.csv 和 genre_summary.csv 提供逐源和体裁总量。短邮件、短新闻相对缺失，长源贡献多个相关片段。

## 统计口径与文件

- keywords_log_likelihood.csv 和 keywords_text_dispersion.csv 均保留原始列。两次均为 ref_corpus=masc_reference、effect=log-ratio、min_freq=3、min_range=5。前者 589 正、161 负、11 个输出零值，后者 588 正、152 负、21 个输出零值。Kitconc 关键词表未列 a、i，原门槛分布表 candidate_dispersion_profile.csv 有 763 项。dispersion_all.csv 为另行获取的全部目标词形分布。
- coverage_comparison.csv 覆盖两库并集 22,619 个小写词形。freq、ref_freq 为出现次数，target_pm、ref_pm 为每百万词，diff_pm 为高考减参考。log_ratio 为两者比值取以 2 为底的对数，零次用 0.5 替代。docs、ref_docs 为出现篇段数，target_rate、ref_rate 为比例，diff_pp 为高考减参考的百分点差，coverage_ratio 为比例之比，参考为零显示 inf。两种 Kitconc 表中的 LOG-RATIO 均为词频效应。
- LL 和 TD 是带方向的对数似然 G²，分别比较出现与未出现的词次、覆盖与未覆盖的篇段。负值指参考更高。按 df=1 的卡方近似计算双向差异 p，覆盖另用双侧 Fisher 精确检验。对全部 22,619 个词形的三组检验分别做 Benjamini–Hochberg 校正，列为 q_LL、q_TD、q_fisher。零频和稀疏计数需谨慎。片段相关性和篇内相关性仍会影响这些检验。
- candidate_types.csv 含全部 5,192 个目标词形，official 标出原始关键词表条目。selected 为原表内任一正向值达到 3.84，按未舍入值判断。这是额外探索标记，未改原始导出。broad 要求两项，cross 要求 TD，freq_only 标识只过 LL。focused 为人工设定的复核规则，要求 LL ≥ 3.84、至少 3 次、覆盖不超过 11 篇、前两篇贡献 ≥ 50%、DP ≥ 0.90、Juilland’s D ≤ 0.70。DP 越低、D 越高通常越分散，低频本身也造成分布不均。此规则不参与正式选词。focused_below_range.csv 另列未进原表的集中词。context_note 为少量人工抽查，空白表示未作具体语义判断。
- candidates_278.csv 一词形一行。candidates_complete.csv 把映射展开为 467 行。gaokao_bnc_coca_family_profile.csv 覆盖所有目标词形。candidate_words_2k_3k.csv 为正式候选交叉结果。form_pos 和 family_band 为摘要。word 是合并大小写的词形，surface_variants 为实见写法。lemma、pos_fine、pos_coarse 沿用原包。occurrence_count、passage_coverage、year_coverage、mapping_years 属于映射行。freq、docs、years 和研究得分属于整个词形，不可跨映射行求和。ambiguous 表示多词元或多粗词性，audit 和 lemma_audit_links.csv 对应原 22 处变化，不应用模拟修订。
- candidate_contexts.csv 收录全部 31,520 个目标位置，正式候选 7,102 处。按 word 关联，raw_start 为 Python 文本读入后的零基位置，context 是压缩空白、标出命中的原文窗口。possible_lemma_pos 保留同词形同 Penn 标签的所有可能解释。penn_context 按 Penn 标签选例，不保证可区分同标签下不同词元。
- v04_304_summary.csv 按旧词元与词性汇总。旧基线为 v0.4 内容词 NOUN、VERB、ADJ、ADV，至少 5 篇、BNC 每百万词 1—500、相对 BNC ≥ 1.5。用词元和粗词性连接旧表。old_rule_comparison.csv 保留新旧任一入选的映射行。prior 指本映射入选旧基线，any_prior 指该词形至少一条旧映射入选。new_vs_v04.csv 仅取完全未关联旧入选项者。旧 BNC 参照和 MASC 的地区、年代、体裁、统计单位均不同。

## 稳定性与限制

- year_holdout_check.csv 只用 2010—2018 年 81 篇 21,551 词筛选长度至少 2、至少 5 篇且 LL 或 TD ≥ 3.84 的词形。2019—2022 年 37 篇 9,969 词单独计算，参考固定。repeat 要求前期入选、后期至少跨 2 年且同一项再次达到门槛。留出集较小，不另要求达到 5 篇。
- by_year、by_paper_category、by_passage_slot、genre_sensitivity_check 四张 CSV 分别逐年、按原卷别、篇序和参考体裁给出组内与删除该组的结果。卷别和 A—E 篇序是已有文章类别，不代表主题或文体。每次均重置词数和篇段分母。drop1 和 drop2 删除词频最高的 1 或 2 篇，同频按清单顺序。min_drop 是逐组删去后两项中较大值的最小值，min_pp、min_pm 记录剩余差值最小值。敏感性只检查统计信号，删除后不重设最低篇数。
- 对原表 761 个词形，以高考年份与 MASC 源文件分别为簇独立放回抽样 2,000 次，种子 20261216，lo_pp、hi_pp 是覆盖百分点差的 2.5% 和 97.5% 分位数。仅 13 个年份，区间未为选词校正，不能证明因果。
- stable_forms.csv 要求正式入选、repeat、覆盖差区间下限大于 0、逐组剔除以及删除最高两篇后仍有至少一个正向指标 ≥ 3.84，并满足正向词频 q_LL 或正向覆盖 q_fisher 小于 0.05。以上规则均可从分列复核，无综合权重。规则为本次补充分析选择，未预注册。实际 38 项均通过词频校正，对低频的纯覆盖信号较保守。

## 如何复现

完整解压，在 Windows 64 位 Python 3.12 环境从 PowerShell 运行 ./reproduce.ps1。脚本新建时间戳目录，读取 input.zip 和 MASC 原包，下载匹配哈希的模型和词族表，按 requirements.txt 安装，再运行微测、正式分析、补充分布、统计和验证。外部下载地址与核验值见 download.py。无需 SQLite。各分析脚本已在独立环境运行，入口脚本通过语法解析，未再次从空机联网安装整套依赖。复现需要外部下载源仍提供相同版本。历史表仅作对照，原始输入和已交付结果不覆盖。
