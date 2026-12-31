# 第三方说明与来源

[分项许可、引用格式与改动](DATA_LICENSES.md)是本声明的一部分。2026-12-17 核对官方来源，2026-12-31 补充 CEFR-J 书面回复及条件。项目原创程序适用 [MIT](LICENSE)。

| 来源 | 随包提供的范围 |
|---|---|
| [GAOKAO-Bench](https://github.com/OpenLMLab/GAOKAO-Bench) · [Apache 2.0](https://github.com/OpenLMLab/GAOKAO-Bench/blob/main/LICENSE) | 本地原库记录材料为用户提供、据称来自该项目的 JSONL。上游仓库许可无法单独确定所有文章与试题的版权。仅保留独立计算的非顺序结果。 |
| [UCREL BNC](https://ucrel.lancs.ac.uk/bncfreq/) | Leech、Rayson、Wilson（2001），CC BY-SA 2.0 UK。含已导入词频数据和改编。 |
| [MASC](https://anc.org/data/masc/) | American National Corpus，CC BY 3.0 US。含统计、清单和比较。 |
| [CEFR-J Wordlist 1.6](https://www.cefr-j.org/download.html) | Yukio Tono，Tokyo University of Foreign Studies。[官方 1.6 下载](https://www.cefr-j.org/data/CEFRJ_wordlist_ver1.6.zip)。含研究词汇改编表和主题译注。CEFR-J 项目不为本工具背书，不监督或推荐本工具。 免费分发、不得出售含该数据的数据集及商业应用登记等条件见 [CEFR-J 分项许可](DATA_LICENSES.md#cefr-j-wordlist-16)。 |
| [BNC/COCA](https://www.eapfoundation.com/vocab/general/bnccoca/) | Paul Nation、EAPFoundation.com。仅供非商业教育的匹配和汇总。 |

## 程序来源

沿用本项目 WordLens 两阶段、v0.3 系列迁移、v0.4 快照中的界面程序、v0.5 程序、关键词实验与项目 A 的代码。旧快照只保留去数据的模板。`app` 保留已发布的 [Exam Vocabulary Explorer v0.5.0](app/README.md) 示例与替换语料入口。其虚构数据只用于演示。旧程序中的输出名称、测试基准和模板占位并不意味着那些私有文件随本包发布。

依赖以安装清单或导入语句引用。没有随包分发上游库、模型权重、虚拟环境或浏览器。请保留各自安装包中的声明。

- [Python](https://www.python.org/psf/license/) 和 [SQLite](https://sqlite.org/copyright.html)。
- [spaCy](https://spacy.io/) 与 [en_core_web_sm](https://github.com/explosion/spacy-models/releases/tag/en_core_web_sm-3.8.0)、[Kitconc](https://pypi.org/project/kitconc/4.1.1/)。
- [NumPy](https://numpy.org/)、[SciPy](https://scipy.org/)、[pandas](https://pandas.pydata.org/)、[openpyxl](https://pypi.org/project/openpyxl/3.1.5/)。
- [Playwright](https://playwright.dev/python/) 与本地浏览器。历史浏览器测试另用 Node.js。

## 语境示例的外部词表

`app` 使用独立编写的短文和模拟表，未附原始工作簿。经授权后可按[输入格式](app/docs/DATA.md)在本地替换。EAPFoundation.com 的 [BNC/COCA Excel](https://www.eapfoundation.com/vocab/general/bnccoca/download/xlsx/index.php) 对应 `families.xlsx`。[CEFR-J 1.6 官方压缩包](https://www.cefr-j.org/data/CEFRJ_wordlist_ver1.6.zip) 中的工作簿对应 `levels.xlsx`。BNC List 1.1 需按词性和词元换算后填入 `rates.csv`。导入前核对版本与许可，导出后保留各来源署名。
