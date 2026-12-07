# ShapeLedger 3.8.0

[下载本版单文件](https://github.com/Veiluna/shapeledger/releases/download/v3.8.0/shapeledger.py) · [完整英文文档](README.md)

本版新增 **New-failure-only CI gate**，1.x 的旧入口仍可直接运行，完整旧用法保留在英文说明后半部分。

Download only `shapeledger.py` into an empty directory. Python 3.11+, no dependencies, repository, examples or network are needed.

```sh
python shapeledger.py check-diff --demo --fail-on-new
```

The demo has **1 newly failing rule** and **1 recovered rule** from two independently computed check products. Expected **exit 1** because `--fail-on-new` detects that new failure. Remove the gate flag for a successful analysis-only exit, or rerun against an unchanged check product.

规则路径采用 exact typed path，例如 `$/k:id`。check 退出码：全通过为 0，失败或证据未知为 1，输入/输出错误为 2。`--save` 只写新文件，拒绝覆盖；名称与标签可能敏感，报告不包含 payload 值。缺失、显式 null、未观测和分母不适用保持区分。

报告同时包含父数组与直接元素路径时，子项各类型的观察数必须与父数组记录的元素类型计数相符。空数组的子项可保持未观察。

check-diff 读取两个已保存检查产物，验证计数及状态一致性，标签必须相同。相同规则 ID 的定义变更单列 rule_changed，不冒充测量回归。证据不足保留 unknown。

类型列表按集合语义比较，单纯排序不会吞掉新增失败；采样上限、截断布尔值、根路径分母、父对象机会数与数组元素数矛盾时返回输入错误。

- Versioned structure contracts
- Required observed paths
- Minimum observation evidence
- Missing-field budgets
- Explicit-null budgets
- Parent-opportunity minimums
- Empty-array restrictions
- Array element type contracts
- Forbidden observed paths
- Editable contract templates
- Saved contract-check regression analysis
- Contract rule lifecycle
- Decidable-to-unknown transitions
- Unknown-to-decidable transitions
- Evidence counter deltas
- Path-level regression groups
- Rule-kind regression groups
- Preserved source provenance
- New-failure-only CI gate
