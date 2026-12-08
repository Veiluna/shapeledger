# ShapeLedger v3.49.0

[下载本版单文件](https://github.com/Veiluna/shapeledger/releases/download/v3.49.0/shapeledger.py) · Python 3.11+ · [在线试用最新版本](https://veiluna.github.io/shapeledger/WORKBENCH_DEMO.html)

**评估允许清单外记录上限。** 从自己的本地JSON/JSONL 样本生成简体中文离线工作台。仅使用 Python 标准库，无需安装依赖、服务器或网络。

```sh
python shapeledger.py workbench --demo --save fields.html
```

[五款工具实用上手指南](https://gist.github.com/Veiluna/1f0e3235d7e26d18eb5b4f601e8943e0)。

直接打开生成的 `fields.html`，在条目上点击查看详情；上方控件可缩小范围。内置演示明确使用合成数据。生成、选择、导出和备注都不代表已人工审阅。

## 使用自己的文件

```sh
python shapeledger.py workbench samples.json --label api --save fields.html
```

如需核对仓库中的合成外部文件，可运行：

```sh
python shapeledger.py workbench examples/shapes.jsonl --label api --save external.html
```

每次使用新的输出路径；已有文件不会被覆盖。输入解析与 UTF-8 编码完成后才会排他发布 HTML。路径和字段名仍然可见，请按自己的数据敏感程度保存在本地。

## 本版新增操作

把旧样例中样本 3 的允许清单载入候选输入，再令上限为 0。结果显示超限 1 条，可下载包含观察范围和样本序号的 JSON。已截断的输入在观察量未超限时显示受限。

## 累积交互能力

- 无样本值的字段工作台
- 字段路径搜索
- 已观察类型明细
- 已观察类型筛选
- 多类型字段筛选
- 显式 null 计数排序
- 可判定的缺失字段
- 类型路径精确深度
- 精确祖先子树
- 结构面包屑导航
- 叶字段视图
- 观察次数排序
- 包含边界的最少观察数
- 字段交接选择
- 无样本值的字段 JSON 下载
- 可编辑的类型契约草案
- 两个字段的证据对照
- 顶层字段分组
- 来源与采样证据
- 可打印的字段交接摘要
- 根记录形状目录
- 查看形状样本序号
- 查看仅出现一次的形状
- 比较独有结构路径
- 比较共有路径的观测类型
- 查看所有形状共有路径
- 反查包含路径的形状
- 反查未观察到路径的形状
- 统计两路径同现
- 定位同现样本序号
- 比较数组元素形状
- 反查数组元素对象形状
- 按结构子树重新分群
- 查看形状记录占比
- 下载形状目录 JSON
- 比较候选新增形状
- 比较候选未观察的旧形状
- 比较共同形状占比
- 检查允许清单外形状
- 评估允许清单外记录上限

## 证据边界

工作台复用现有 profiler，所有明细和下载都只包含结构与计数，不包含样本值。显式 null 是已观察值，与缺失不同；根或数组元素没有对象字段缺失分母时保留未知／不适用。一个 JSON 文档作为一个样本，根数组也不例外；JSONL 每行一个 JSON 样本。截断与未知元数据按真实输入保留，不能推断生产事件或完整覆盖。

```sh
python shapeledger.py workbench samples.jsonl --format jsonl --max-samples 100 --label api --save limited.html
python shapeledger.py profile samples.json --label api --save baseline.json
python shapeledger.py workbench baseline.json --baseline --label api --save saved-baseline.html
python shapeledger.py --help
```

详见[本版验证记录](VALIDATION.md)。[可选英文参考](README.en.md)保留历史命令说明；其中旧附件链接明确属于历史版本，不作为本版下载。
