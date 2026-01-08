# scenario2abacus

从自然语言场景生成 ABACUS 计算输入目录的工具。

## 功能

- 输入：自然语言文本（中文/英文混合）
- 输出：ABACUS 输入目录（INPUT, STRU, KPT）以及审计文件（valuelist.json, plan.json）

## 安装

```bash
pip install -e .
```

## 使用方法

### 安装

```bash
# 基础安装
pip install -e .

# 安装 OpenAI 支持（可选）
pip install -e ".[openai]"
```

### 命令行

```bash
# 使用启发式方法（无 LLM）
python -m scenario2abacus.cli "计算块体晶体的单点能量，使用自旋极化" --out run1 --no-llm

# 使用 OpenAI LLM（需要设置 OPENAI_API_KEY 环境变量）
export OPENAI_API_KEY=your_key_here
python -m scenario2abacus.cli "计算块体晶体的单点能量，使用自旋极化" --out run1 --llm-provider openai --model gpt-4o

# 使用 DeepSeek LLM（需要设置 DEEPSEEK_API_KEY 环境变量）
export DEEPSEEK_API_KEY=your_key_here
python -m scenario2abacus.cli "计算块体晶体的单点能量，使用自旋极化" --out run1 --llm-provider deepseek --model deepseek-chat

# Windows 设置环境变量
# set OPENAI_API_KEY=your_key_here
# python -m scenario2abacus.cli "计算块体晶体的单点能量" --out run1 --llm-provider openai

# set DEEPSEEK_API_KEY=your_key_here
# python -m scenario2abacus.cli "计算块体晶体的单点能量" --out run1 --llm-provider deepseek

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

## 运行测试

```bash
pytest tests/test_end2end.py -v
```

## 项目结构

```
scenario2abacus/
├── __init__.py
├── schema.py              # Slot/value 枚举定义
├── recall.py              # 候选召回（关键词匹配）
├── llm_select.py          # LLM 选择器
├── heuristic_select.py    # 启发式选择（无 LLM）
├── normalize.py           # 值归一化
├── validate.py            # 校验和冲突检测
├── planner.py             # 从 valuelist 生成 plan
├── pipeline.py            # 主流程入口
├── cli.py                 # 命令行接口
└── abacus_emit/
    ├── __init__.py
    ├── input_file.py      # 生成 INPUT
    ├── stru_file.py       # 生成 STRU
    └── kpt_file.py        # 生成 KPT
```

