# ShapeLedger 2.8.0

[下载本版单文件](https://github.com/Veiluna/shapeledger/releases/download/v2.8.0/shapeledger.py) · [完整英文文档](README.md)

本版新增 **Forbidden observed paths**，1.x 的旧入口仍可直接运行，完整旧用法保留在英文说明后半部分。

Download only `shapeledger.py` into an empty directory. Python 3.11+, no dependencies, repository, examples or network are needed.

```sh
python shapeledger.py check --demo
```

Expected **exit 1**: the synthetic optional field includes an explicit null, but its allowed-type rule permits only string. Add `null` to that rule and adjust the other displayed limits to try a passing policy.

规则路径采用 exact typed path，例如 `$/k:id`。check 退出码：全通过为 0，失败或证据未知为 1，输入/输出错误为 2。`--save` 只写新文件，拒绝覆盖；名称与标签可能敏感，报告不包含 payload 值。缺失、显式 null、未观测和分母不适用保持区分。

- Versioned structure contracts
- Required observed paths
- Minimum observation evidence
- Missing-field budgets
- Explicit-null budgets
- Parent-opportunity minimums
- Empty-array restrictions
- Array element type contracts
- Forbidden observed paths
