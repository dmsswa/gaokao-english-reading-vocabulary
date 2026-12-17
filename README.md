# 高考英语阅读词汇筛选工具 v0.5

**[English](README_EN.md) · [下载完整版本](https://github.com/dmsswa/gaokao-english-reading-vocabulary/releases/tag/v0.5.0) · [研究简报](analysis/ProjectA/项目A研究简报.md) · [复现指南](docs/REPRODUCE.md) · [数据许可](DATA_LICENSES.md)**

一个词频繁出现，是因为某篇文章反复用到它，还是因为它出现在很多篇文章里？这里可以从 2010—2022 年的 118 篇高考英语阅读材料出发，按拼写、词元、词性、出现频率、篇章覆盖、词族、等级和主题组合筛选，再对照 MASC 书面材料。

## 直接使用

下载 Release 中的 `gaokao-english-reading-vocabulary-v0.5.0.zip`，解压后双击 **[site/index.html](site/index.html)**。不需要安装 Python 或启动服务器。GitHub 文件页展示源码。

1. 在词元模式选择 2K、B1、“工作与职业”和名词，搜索 `researcher`。这个词出现 25 次。打开详情，可以看到关联写法、词族、主题和出现年份。切换至原始词形，可以分开查看两种写法。
2. 重置后选择“突出候选”，会得到 286 个词元与词性组合。可以继续按篇数、次数或单篇占比筛选。CSV 导出包含全部匹配行与比较依据。
3. 原句和全文仅在具有相应权利的本地环境中使用。若要试用高亮、全文和例句导出，请打开 [app/demo.html](app/demo.html)。这是之前独立编写的六篇演示，等级与参考值均为模拟数据，与主站数据分开。

## 可以从数据读出什么

项目 A 的词元比较在原筛选规则之外找到了 [55 个内容词条](data/core/lemma/new_candidates.csv)，其中 [13 个](data/core/lemma/new_stable.csv) 满足该轮稳定性条件。它们都在 1K 词族中。例如名词 `year` 出现在 58/118 篇目标文章和 253/1,000 个参考片段。只看较低频词族会错过这样的分布差异。

语料题材、年代和切片长度都会影响比较。词族等级不代表学生的实际掌握程度，样本突出也不代表必考。主题来自词表，具体词义仍需回到有权使用的原文判断。

## 数据入口

| 需求 | 文件 |
|---|---|
| 4,774 个词元词性组合，6,470 个词形词性组合 | [词元表](data/core/v05/vocabulary_lemma.csv) · [词形表](data/core/v05/vocabulary_form.csv) · [候选表](data/core/v05/candidates.csv) |
| 查询词形、词族、CEFR-J、主题 | [映射](data/core/v05/form_lemma_map.csv) · [词族](data/bnccoca/v05/family_match.csv) · [分级](data/core/v05/cefrj_match.csv) · [主题词](data/core/v05/topic_words.csv) · [文章与主题](data/core/v05/article_topics.csv) |
| 对照两库与留出结果 | [词形](data/core/form) · [词元](data/core/lemma) · [体裁与片段](data/core/v05/masc_reference_manifest.csv) · [原版方法](analysis/v0.5/docs/数据与方法.md) |
| 既有筛选分组 | [学习者重要性 1,337](data/core/selection/learner.csv) · [阅读特殊价值 248](data/core/selection/exam.csv) · [交集 45](data/core/selection/overlap.csv) |
| 直接查询数据库 | [公开 SQLite 压缩包](database/sqlite/public.sqlite.zip) · [字段与查询](database/README.md) · [BNC 分年比较](data/bnc/stability) |
| 代码与记录 | [构建脚本](scripts) · [历史分析程序](analysis) · [数据库迁移](database/migrations) · [测试记录](docs/VALIDATION.md) · [排除范围](docs/EXCLUSIONS.md) |

三个筛选组按早期内容词口径统计。网页的 286 项包含功能词，与 248 项的分组规则不同。各层不能直接相加。[数据表清单](data/inventory.csv)记录来源、行数与摘要。[完整包清单](MANIFEST.tsv)记录交付文件。

**授权范围**　[MIT](LICENSE) 只适用于项目原创代码。词族匹配取自 Paul Nation、EAPFoundation.com，仅供非商业教育使用。BNC、MASC、CEFR-J 保留各自的署名与使用条件。复用数据或网页前请先读[第三方声明](THIRD_PARTY_NOTICES.md)。
