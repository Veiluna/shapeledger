# 结构对照与证据边界

ShapeLedger 只比较所给样本的结构，不输出样本值，也不将差异解释为生产事件。

## 本地输入

```sh
python shapeledger.py compare before.json after.json
python shapeledger.py profile before.json --label api --save before-baseline.json
python shapeledger.py compare before-baseline.json after.json --baseline --expect-label api
```

一个 JSON 文档作为一个样本；JSONL 每行一个 JSON 样本。类型路径使用 `$`、`/k:` 对象键和 `/i:*` 数组元素，路径中的转义保持原义。

## 分开表达观察状态

- 显式 null：字段存在且已观察到空值。
- 缺失：已观察父对象中没有该字段，分母为该父对象观察次数。
- 未观察／未知：没有足够证据推断该字段的类型或存在性。
- 根节点和数组元素没有对象字段缺失分母时，保留未知／不适用。
- 空数组不能证明元素类型；样本中的未出现不能证明生产环境不存在。

## 已保存基线

基线使用自己的标签、schema、shard 标识和截断元数据。比较前先校验两侧输入，旧侧缺失的元数据保持未知，不把基线包装对象重新当作样本。

```sh
python shapeledger.py compare before-baseline.json after-baseline.json --against-baseline --expect-label api
python shapeledger.py workbench before-baseline.json --baseline --label api --save fields.html
```

## 契约与回归

```sh
python shapeledger.py contract-template before-baseline.json --expect-label api > contract.json
python shapeledger.py check before-baseline.json --expect-label api --contract contract.json --save check-before.json
python shapeledger.py check-diff check-before.json check-after.json --output markdown
```

自动生成的允许类型规则只是可编辑草案，采纳前请核对。规则定义变化与测量回归分开报告。`check` 的成功、失败、未知分别依据实际聚合证据，不能把未知当作通过。只有明确启用的门禁才按对应规则决定退出码。

所有目标文件都必须为新路径。生成、选择、导出或指纹一致均不构成人工审阅。
