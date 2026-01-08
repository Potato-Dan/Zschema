# Value Catalog 实现总结

## 新增/修改的文件

### 新增文件

1. **scenario2abacus/catalog_schema.py**
   - 定义允许的 input_settings key 白名单
   - 包含 calculation, scf_thr, kspacing, gamma_only, symmetry 等 ABACUS INPUT 参数键
   - 支持 out_* 前缀的键

2. **scenario2abacus/catalog_validate.py**
   - 实现 `validate_catalog()` 校验器
   - 检查格式约束（所有 slot、所有 option、option 值精确匹配）
   - 检查语义约束（强制参数、禁止项等）
   - 返回 (is_valid, errors) 元组

3. **scenario2abacus/catalog_llm.py**
   - 实现 `build_catalog_prompt()` 构建 LLM prompt
   - 实现 `generate_catalog_with_llm()` 带自动纠错机制
   - 实现 `generate_fallback_catalog()` 无 LLM 时的确定性 fallback
   - 提供 CLI：`python -m scenario2abacus.catalog_llm --out value_catalog.json [--no-llm]`

4. **tests/test_catalog_llm.py**
   - 测试 fallback catalog 格式和语义约束
   - 测试 LLM 纠错机制
   - 测试校验器功能

### 修改文件

1. **scenario2abacus/schema.py**
   - 删除 `structure_source` 的两个无效 option：
     - "按常见原型/标准结构生成一个"
     - "我有空间群/对称信息"

2. **scenario2abacus/recall.py**
   - 删除对应的关键词映射

## 运行命令

### 生成 value_catalog.json（无 LLM，使用 fallback）

```bash
python -m scenario2abacus.catalog_llm --out value_catalog.json --no-llm
```

### 使用 LLM 生成（需要接入 llm_func）

```python
from scenario2abacus.catalog_llm import generate_catalog_with_llm

def my_llm_func(prompt: str) -> str:
    # 调用你的 LLM API
    return response

catalog = generate_catalog_with_llm(my_llm_func, "value_catalog.json", max_rounds=3)
```

### 运行测试

```bash
# 手动测试（不依赖 pytest）
python test_catalog_manual.py

# pytest 测试（需要安装 pytest）
pytest tests/test_catalog_llm.py -v
```

## 功能特性

### 格式约束
- ✅ 顶层包含所有 slot
- ✅ 每个 slot 包含所有 option（按 schema 顺序）
- ✅ option 值精确匹配 schema 枚举
- ✅ 无参数补丁时不出现 input_settings 字段
- ✅ 禁止空的 input_settings: {}

### 语义约束
- ✅ `structure_source['从文件导入结构']` 不允许 input_settings
- ✅ `system_form['表面/薄膜（slab）']` 必须包含 symmetry=0, dip_cor_flag=1, efield_flag=1, vdw_method="d3_bj"
- ✅ `system_form['分子/团簇（非周期）']` 必须包含 symmetry=0, gamma_only=1
- ✅ `task['单点/自洽（SCF）']` 必须包含 scf_thr, scf_nmax
- ✅ `task['结构优化（relax）']` 和 `task['晶胞优化（cell-relax）']` 必须包含 relax_method="bfgs_trad"

### 自动纠错
- ✅ 最多 3 轮纠错
- ✅ 每轮将 errors 列表拼进 prompt
- ✅ 失败时回退到 fallback catalog

### Fallback Catalog
- ✅ 最小可用，只包含强制参数
- ✅ 无 LLM 时可离线运行
- ✅ 通过所有格式和语义校验

## 生成的 value_catalog.json 示例

```json
{
  "system_form": [
    {"option": "块体晶体/固体（周期）"},
    {
      "option": "表面/薄膜（slab）",
      "input_settings": {
        "symmetry": 0,
        "dip_cor_flag": 1,
        "efield_flag": 1,
        "vdw_method": "d3_bj"
      }
    },
    {"option": "纳米线/链（1D）"},
    {
      "option": "分子/团簇（非周期）",
      "input_settings": {
        "symmetry": 0,
        "gamma_only": 1
      }
    },
    ...
  ],
  ...
}
```

## 下一步

后续可以将 catalog 接入 `planner.py` 和 `param_map.py`，在生成 plan 和 INPUT 参数时合并 catalog 中的 input_settings。

