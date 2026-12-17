# 输入与输出 / Data format

## 文章

输入目录中唯一必需的文件是 UTF-8 编码的 `corpus.json`。下面是可直接使用的最小输入。更完整的例子见 [演示语料](../examples/corpus.json)。

```json
{
  "name": "Miniature",
  "target": [
    {"id": 1, "year": 2024, "title": "At the pond",
     "sentences": [["We draw boats.", "We/PRON draw/VERB boats/boat/NOUN"]]}
  ],
  "reference": [
    {"id": 1, "year": 2023, "title": "Workshop",
     "sentences": [["We draw maps.", "We/PRON draw/VERB maps/map/NOUN"]]}
  ]
}
```

- `target` 为需要探索的文章，`reference` 为比较用的文本。两组均至少一篇。两组内的每条记录各算一个篇章单位。`id` 为组内唯一正整数，`year` 为整数，`title` 为非空字符串。
- `sentences` 按原文顺序，元素为 `[原句, 标注字符串]`。每句至少一个可识别的词。标注间用空格分隔。格式为 `原拼写/词元/词性`，词元与拼写规范化后相同时可写 `原拼写/词性`。
- 切分规则为 `[A-Za-z]+(?:['’\-][A-Za-z]+)*`，只支持英语字母以及词中撇号和连字符。标点和数字仍保存在原文中。原拼写须与原句逐项一致，含大小写。若上游拆分缩写或复合词，请在导入前对齐，不能直接混用不同切分口径。
- 词性支持 `NOUN VERB PROPN ADJ ADV PRON ADP DET AUX CCONJ SCONJ NUM PART INTJ X`。需要自行提供标注，构建器不调用在线服务或语言模型。
- 句间统一插入一个换行。位置按 Unicode 码点计，首位为 0，右端不含。保留实见写法，匹配键转小写并将弯撇号统一为直撇号。

## 可选词表

CSV 使用 UTF-8，可带 BOM。首行字段及顺序与示例一致。无须准备全部词表。缺少词表时，对应等级、标签或外部倍数为空。需要外部倍数的快捷筛选可能没有结果。

| 文件 | 列与取值 |
|---|---|
| [families.csv](../examples/families.csv) | `form,head,band`，实见词形、词族头词、1 到 25 的整数。每个成员一行，头词本身也要列出。 |
| [levels.csv](../examples/levels.csv) | `headword,pos,level,core1,core2,threshold`。等级限 A1、A2、B1、B2。词性可用上述代码或 [TAGS](../src/resources.py) 中的英文标签。后三列可空，下位项必须带上位项。多义或多等级保留多行。 |
| [rates.csv](../examples/rates.csv) | `lemma,pos,per_million`。每个词元与词性组合仅一行，频率为 0 至 1000000 的有限数值。必须先统一词性口径与统计单位。 |

用 `families.xlsx` 或 `levels.xlsx` 代替同名 CSV 时，先移走相应 CSV，避免混用。两种 Excel 均跳过第一行。前者读取活动表的等级、头词、带括号次数的成员列表、附加列。后者读取 `ALL_sep` 的六列，顺序与分级 CSV 相同。只使用已保存的值，不执行宏或计算公式。版本与获取方式见[来源记录](../../THIRD_PARTY_NOTICES.md)。

## 网页内部数据

构建结果的 `script#dataset` 是 JSON。研究复用也可在 Python 中从 `src` 导入 `build`，调用 `build.analyze(Path(...))` 获取同一对象。

| 键 | 内容 |
|---|---|
| `totals` | 目标篇数、目标年份数、目标词次、参考词次、参考篇数 |
| `docs` | 目标文章 ID 对应年份、显示分隔符、标题、全文 |
| `occ` | 每次出现的文章 ID、词起止、句起止、实见拼写 |
| `links` | 每个词形、词元、词性映射对应词形、词元、词族列表、分级行、预留说明、出现索引、主题索引。词性随所属词条读取。 |
| `topics` | 分类来源字段、标签、父标签。父标签只用于下位项。 |
| `rows` | `lemma` 与 `form` 中每行含词、词性、次数、篇数、年数、单篇最高占比、出现索引和可选外部词频比较 |
| `facets` | 各模式与 rows 同序。每行含映射索引和比较数组，依次为目标次数与篇数、参考次数与篇数、LL、TD、候选标记、两边每百万词次数、Log-ratio。 |

CSV 按当前排序导出所有匹配词条，覆盖所有分页。每行有一个带【】的例句、匹配位置数、年份、文章 ID、映射 ID 等。`M00001` 代表本次构建的第一条映射。ID 不保证跨版本稳定。语境窗口的年、篇选择只影响浏览。CSV 的覆盖率与占比是 0 到 1 的小数。多值汇总列无法逐项配对，精确连接请使用映射索引。

