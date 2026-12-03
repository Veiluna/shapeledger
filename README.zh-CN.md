# shapeledger 1.30.0

[下载单文件](https://github.com/Veiluna/shapeledger/releases/download/v1.30.0/shapeledger.py) · [英文完整说明](README.md)

**无原始值的 CI 交接摘要**。只需下载 `shapeledger.py` 到空目录（Python 3.11+），运行：

```sh
python shapeledger.py inspect --demo --view handoff
```

无需仓库、示例文件、第三方依赖或网络。演示走真实校验与检查逻辑，包含3个样本、8条观测路径；optional 在3个父对象中出现2次，其中显式 null 与缺失分别统计。[实际输出](DEMO_OUTPUT.json)。

累计视图：

- `paths`：路径目录
- `types`：已知类型分布
- `missing`：缺失字段排名
- `nulls`：显式 null 排名
- `multitype`：多类型路径
- `empty-arrays`：空数组路径
- `deepest`：最深路径
- `opportunities`：父对象机会数
- `low-sample`：低样本路径
- `children`：对象子字段清单
- `elements`：数组元素类型清单
- `null-only`：仅 null 路径
- `complete`：完整出现字段
- `optional`：可选字段
- `sparsity`：稀疏度区间
- `depths`：路径深度分组
- `exact`：路径精确查询
- `coverage`：覆盖概况门禁
- `handoff`：无原始值的 CI 交接摘要

真实数据先用 profile 导出新具名基线，再运行 `inspect baseline.json --expect-label 标签 --view 视图`。基线先校验，保留 schema、标签、shard 和截断元数据；旧基线缺失的元数据保持未知。根和数组元素没有对象字段分母；仅列已观测路径，不虚构未观测字段。输出仅路径、字段名、类型和聚合计数；名称与标签本身仍可能敏感。检查不创建文件，保存须由调用者显式重定向。

低样本阈值由 `--min-observations` 指定，严格小于阈值时列出。

精确路径须提供 `--path`；未观测路径返回空列表。

覆盖视图可用 `--min-complete-fraction` 门禁：完整观测字段数/有父对象分母的字段数。未知或低于阈值返回1，通过返回0；该门禁仅可用于 coverage。结果仅代表样本证据。

[完整命令与兼容指南](COMPARISON_REFERENCE.md) · [逐步 CI 流水线](README.md) · [验证](VALIDATION.md)
