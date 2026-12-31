# 数据使用范围 · Data licenses

v0.5 是分来源发布的研究资料集。根目录 [MIT](LICENSE) 适用于项目原创程序。CSV、数据库、网页载入的资料、研究文档与外部依赖分别处理。将多个来源放在同一个 ZIP、SQLite 或 HTML 中，不会改变任一来源的许可。下列说明也适用于网页导出的相应字段。

## BNC 词频表

Geoffrey Leech, Paul Rayson and Andrew Wilson (2001). *Word Frequencies in Written and Spoken English: based on the British National Corpus.* Longman, London. [UCREL 配套频表](https://ucrel.lancs.ac.uk/bncfreq/) · [CC BY-SA 2.0 UK: England & Wales](https://creativecommons.org/licenses/by-sa/2.0/uk/) · [法律文本](https://creativecommons.org/licenses/by-sa/2.0/uk/legalcode)。

- 包括 [List 1.1](https://ucrel.lancs.ac.uk/bncfreq/lists/1_1_all_fullalpha.zip) 和 [List 4.1](https://ucrel.lancs.ac.uk/bncfreq/lists/4_1_imagvinform_alpha.txt) 的已导入数据。List 2.3 只有来源说明。
- `data/bnc`、数据库 `reference_*` 系列表中的频表及其改编、网页 BNC 频率与倍数部分，沿用上述署名与相同方式共享许可。保留上述作者、出处、许可链接和修改说明。再分发改编频表时采用同样许可。词族数据的非商业条件不扩展到这些频表。
- 改动包括字符规范化、词性映射、部分限定词和代词合组、按键合并、频率比较、分年计算、重排和公开投影。原始频率的舍入零值予以保留。此许可只涉及列出的频表，不涉及 BNC 原文。

## MASC

[American National Corpus Project, Manually Annotated Sub-Corpus (MASC)](https://anc.org/data/masc/)，[500K data only](https://anc.org/data/masc/downloads/data-download/)，[CC BY 3.0 United States](https://creativecommons.org/licenses/by/3.0/us/)。

`data/core/form`、`lemma`、`v05`、`selection` 中的 MASC 片段与来源清单、参考频数、篇数、体裁及对照指标，数据库与页面中的对应部分，沿用 MASC 署名与许可。项目筛选书面体裁、切段、排除过短片段、对齐、标注、统计并计算对照指标。保留来源、许可及改动记录，不暗示原作者认可研究结论。

## CEFR-J Wordlist 1.6

The CEFR-J Wordlist Version 1.6. Compiled by Yukio Tono, Tokyo University of Foreign Studies. Retrieved from [the CEFR-J download page](https://www.cefr-j.org/download.html) on 16 December 2026. [Wordlist 1.6 官方下载](https://www.cefr-j.org/data/CEFRJ_wordlist_ver1.6.zip). 版权所有者为东京外国语大学投野由纪夫研究室。

`data/core/v05` 中的 `cefrj_match`、`topic_*`、`article_topics`、等级汇总、统一表和候选表对应列，以及数据库、网页与 `extend.js` 的标签，属于按研究词汇改编的词表。按词性和实见拼写或词元匹配，保留多等级、原分类层级和空值，分歧项留待复核。中文标签为项目译注。使用这些改编资料请同时保留上述引用、版本和来源，按实际使用日期补充引用。

依据包括下载页 Wordlist 1.6 专节和 2026-12-31 收到的 CEFR-J 项目负责人书面回复。回复允许本项目在已申请用途内免费使用该资源，包括商业应用；已申请用途包括按词元与词性匹配、等级与主题标注、中文主题译注、汇总统计、免费公开网页、嵌入匹配子集的离线 HTML，以及 GitHub 上的匹配结果和汇总 CSV。回复按申请用途作出，未逐项授予其他格式或下游用途的独立许可。

- 保留作者、资源名称、版本、官方下载链接及改动记录。
- 明确声明：CEFR-J 项目不为本工具背书，不监督或推荐本工具。The CEFR-J Project does not officially endorse, supervise, or recommend this tool.
- 基于其数据的新开放语言资源在分发时须按相同条件免费提供，不得出售包含该数据的数据集。该条针对语言资源，并不表示商业应用本身须免费。
- 如开发商业应用或程序，须向 CEFR-J 项目商业许可数据库登记名称及产品详情（如 URL）。本工具目前免费使用，其他来源（尤其 BNC/COCA 词族）的限制不变。

本项目仅使用所述词表，未采用 CAN-DO 描述语、未重新托管完整工作簿。未经另行确认，勿扩大到原始完整工作簿、其他 CEFR-J 资源、申请范围之外的用途或下游商业再分发。另见[项目联系页](https://cefr-j.org/contact_eng.html)。

## BNC/COCA 词族

I. S. P. Nation, *The BNC/COCA Level 6 word family lists*. [EAPFoundation.com 词族页面与使用条款](https://www.eapfoundation.com/vocab/general/bnccoca/)。v0.5 使用该页 v2.0.0。历史对照列还涉及旧版 v1。

**仅限非商业教育用途，需注明 EAPFoundation.com 和作者。** Educational, non-commercial use only. Acknowledge EAPFoundation.com and Paul Nation. 适用于 `data/bnccoca`、`v05_family_match`、对应的等级字段、词族筛选、研究报告的词族标记与网页中的匹配子集。根据该词族页对内容复用和改编的说明，仅为教育提供按项目词形匹配、筛选、重排的结果。未提供完整 Excel 或独立词族库，不主张转授权或已取得个别书面许可。商业使用、重新托管原表等用途须自行核实授权。

## 其他资料

本项目不对原考试材料主张权利。公开的是没有句序与词序的计数、分类、映射和比较结果。项目作者的独立研究说明与数据请注明本项目、版本及文件，第三方部分仍按上文处理。项目没有为全部数据声明统一开放许可。
