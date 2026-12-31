# 高考英语阅读词汇筛选工具

用 118 篇高考英语阅读文章的真实统计，查一个词出现了多少次、分布在哪些年份和文章中，也可以按词性、等级和主题筛选，再导出自己的词单。

[![在线使用词汇筛选工具](docs/online.svg)](https://dmsswa.github.io/gaokao-english-reading-vocabulary/)

**[直接打开网页](https://dmsswa.github.io/gaokao-english-reading-vocabulary/)**　手机和电脑都能用，无需下载、注册或安装软件。　[English](README_EN.md)

### 试查一个词

1. 在搜索框输入 `researcher`。词元模式会把单复数合在一起，共出现 25 次。
2. 点击这一行，查看词族、等级、主题和各年份的文章分布。切换到“原始词形”，可以分别看两种拼写。
3. 点击列名排序，或添加次数和篇数条件。点击“导出 CSV”保存符合条件的全部词条。

**正式网页展示真实聚合统计，不内置高考原文。** 点击词条后可按年份、卷别和篇章追溯原始文件名；若已持有有权使用的原始 TXT，可在词条详情中一次选取原项目 `target_raw` 文件夹并查看本地原文与匹配写法高亮。[原文追溯说明](docs/SOURCE_TRACE.md)。研究包内 [app/demo.html](app/demo.html) 使用原创校园短文和模拟词表，不能作为高考统计依据。

### 需要离线使用或研究资料？

| 用途 | 下载 | 使用方法 |
|---|---|---|
| 学生离线使用 | [单文件网页 · 约 3 MB](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/latest/download/gaokao-vocabulary.html) | 只下载这一个 HTML 文件，用浏览器打开即可。 |
| 研究或开发 | [完整研究包 · ZIP](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/latest/download/research.zip) | 解压后查看数据、源码、方法、测试与许可。内含数据库压缩包。 |
| 独立查询数据库 | [SQLite 数据库 · 约 46 MB](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/latest/download/public.sqlite.zip) | 解压得到 `public.sqlite`，参见[字段说明与 SQL 示例](database/README.md)。 |

[版本与校验信息](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/latest) · [复现步骤](docs/REPRODUCE.md) · [数据许可](DATA_LICENSES.md)

## 研究背景与方法

研究范围为 2010—2022 年的 118 篇阅读材料。比较对象是 MASC 的 1,000 个书面片段。词频比较按各自总词数换算，覆盖比较按两边各自的篇数计算。BNC 参考频率、BNC/COCA 词族和 CEFR-J 分级分别保留。[研究简报](analysis/ProjectA/项目A研究简报.md)

项目 A 的词元比较在原筛选规则之外找到了 [55 个内容词条](data/core/lemma/new_candidates.csv)，其中 [13 个](data/core/lemma/new_stable.csv) 满足该轮稳定性条件。它们都在 1K 词族中。例如名词 `year` 出现在 58/118 篇目标文章和 253/1,000 个参考片段。只看较低频词族会错过这样的分布差异。

语料题材、年代和切片长度都会影响比较。词族等级不代表学生的实际掌握程度，样本突出也不代表必考。主题来自词表，具体词义仍需回到有权使用的原文判断。

## 数据入口

| 需求 | 文件 |
|---|---|
| 4,774 个词元词性组合，6,470 个词形词性组合 | [词元表](data/core/v05/vocabulary_lemma.csv) · [词形表](data/core/v05/vocabulary_form.csv) · [候选表](data/core/v05/candidates.csv) |
| 查询词形、词族、CEFR-J、主题 | [映射](data/core/v05/form_lemma_map.csv) · [词族](data/bnccoca/v05/family_match.csv) · [分级](data/core/v05/cefrj_match.csv) · [主题词](data/core/v05/topic_words.csv) · [文章与主题](data/core/v05/article_topics.csv) |
| 对照两库与留出结果 | [词形](data/core/form) · [词元](data/core/lemma) · [体裁与片段](data/core/v05/masc_reference_manifest.csv) · [原版方法](analysis/v0.5/docs/数据与方法.md) |
| 既有筛选分组 | [学习者重要性 1,337](data/core/selection/learner.csv) · [阅读特殊价值 248](data/core/selection/exam.csv) · [交集 45](data/core/selection/overlap.csv) |
| 直接查询数据库 | [公开 SQLite 压缩包](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/latest/download/public.sqlite.zip) · [字段与查询](database/README.md) · [BNC 分年比较](data/bnc/stability) |
| 代码与记录 | [构建脚本](scripts) · [历史分析程序](analysis) · [数据库迁移](database/migrations) · [测试记录](docs/VALIDATION.md) · [排除范围](docs/EXCLUSIONS.md) |

三个筛选组按早期内容词口径统计。网页的 286 项包含功能词，与 248 项的分组规则不同。各层不能直接相加。[数据表清单](data/inventory.csv)记录来源、行数与摘要。[完整包清单](MANIFEST.tsv)记录交付文件。

## 参与开发

请从本仓库的 `main` 分支提交修改。网页构建入口为 [scripts/build_site.py](scripts/build_site.py)，生成 [site/index.html](site/index.html)，合入后自动同步至 `gh-pages`。请勿手工维护发布分支。

[贡献与测试指南](docs/CONTRIBUTING.md) · [历史文件路径对照](docs/SHARED_FILES.tsv) · [问题反馈](https://github.com/dmsswa/gaokao-english-reading-vocabulary/issues)

## 授权

　[MIT](LICENSE) 只适用于项目原创代码。词族匹配取自 Paul Nation、EAPFoundation.com，仅供非商业教育使用。BNC、MASC 保留各自的署名与使用条件。CEFR-J Wordlist 1.6 已获本项目申请用途的书面许可，须署名、保留版本与下载链接、明确无官方背书，并按其条件分发语言资源；商业应用须登记。复用数据或网页前请先读[第三方声明](THIRD_PARTY_NOTICES.md)。
