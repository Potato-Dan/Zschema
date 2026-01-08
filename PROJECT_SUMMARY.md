# 项目交付总结

## 1. 文件树

```
Zschema/
├── scenario2abacus/
│   ├── __init__.py
│   ├── schema.py              # Slot/value 枚举定义
│   ├── recall.py              # 候选召回（关键词匹配）
│   ├── llm_select.py          # LLM 选择器
│   ├── heuristic_select.py    # 启发式选择（无 LLM）
│   ├── normalize.py           # 值归一化
│   ├── validate.py            # 校验和冲突检测
│   ├── planner.py             # 从 valuelist 生成 plan
│   ├── pipeline.py            # 主流程入口
│   ├── cli.py                 # 命令行接口
│   └── abacus_emit/
│       ├── __init__.py
│       ├── input_file.py      # 生成 INPUT
│       ├── stru_file.py       # 生成 STRU
│       └── kpt_file.py        # 生成 KPT
├── tests/
│   ├── __init__.py
│   └── test_end2end.py        # 端到端测试（10个用例）
├── setup.py
├── pytest.ini
├── README.md
├── .gitignore
└── test_manual.py             # 手动测试脚本
```

## 2. 如何运行

### 安装

```bash
pip install -e .
```

### 命令行使用

```bash
# 使用启发式方法（无 LLM）
python -m scenario2abacus.cli "计算块体晶体的单点能量，使用自旋极化" --out run1 --no-llm

# 提供结构文件
python -m scenario2abacus.cli "从CIF文件导入结构" --out run2 --structure-file structure.cif --no-llm
```

### Python API

```python
from scenario2abacus.pipeline import generate

valuelist, plan = generate(
    "计算块体晶体的单点能量",
    "output_dir",
    use_llm=False  # 或 True（需要提供 llm_func）
)
```

## 3. 关键模块说明

### schema.py
定义 7 个 slot 及其枚举值（system_form, structure_source, task, k_scheme, method_options, properties, run_accel）

### recall.py
基于关键词匹配召回每个 slot 的 top-8 候选值，支持中英文关键词

### llm_select.py
构建 LLM prompt，要求从候选中选择，解析 JSON 响应并验证值在候选中

### heuristic_select.py
无 LLM 时的启发式选择：single 选第一个候选，multi 选所有匹配的候选

### normalize.py
确保所有输出值都在 schema 枚举中，过滤无效值

### validate.py
校验 single/multi 类型规则，检测 SOC + relax/cell-relax/MD 冲突

### planner.py
从 valuelist 生成 plan.json：决定 calculation、kspacing/KPT、默认参数、冲突提示

### abacus_emit/input_file.py
根据 plan 生成 ABACUS INPUT 文件，包含保守默认值（可运行）

### abacus_emit/stru_file.py
生成 STRU：支持复制已有 STRU，其他格式生成 stub 并提示

### abacus_emit/kpt_file.py
生成 KPT：根据 k_scheme 决定内容，kspacing 模式下标记为 optional

### pipeline.py
主流程：召回 → 选择 → 归一化 → 校验 → 规划 → 生成文件

### cli.py
命令行接口，处理参数和输出

## 4. 测试如何运行

### 运行 pytest 测试（需要安装 pytest）

```bash
pip install pytest
pytest tests/test_end2end.py -v
```

### 运行手动测试脚本

```bash
python test_manual.py
```

### 测试覆盖

- 文件生成（INPUT, STRU, KPT, valuelist.json, plan.json）
- valuelist 格式校验（single/multi 类型）
- 值在 schema 枚举中
- SOC + relax 冲突检测
- 10 个端到端测试用例

## 5. 特性

✅ 支持中英文混合输入  
✅ 无 LLM 时可离线运行（启发式方法）  
✅ 受限选择：LLM 只能从候选中选  
✅ 冲突检测：SOC + relax/cell-relax/MD  
✅ 解耦设计：k点、力/应力不进入 valuelist  
✅ 可审计：valuelist.json 和 plan.json 记录所有决策  
✅ 保守默认：生成的 INPUT 可直接运行（需替换 STRU）

