# Key-Only 改造总结

## 修改/新增的文件列表

1. **tools/build_abacus_catalog.py**（新增）
   - 生成 ABACUS 参数 key 的权威目录
   - 输出 `scenario2abacus/catalog/input_keys.json`、`stru_keys.json`、`kpt_keys.json`

2. **scenario2abacus/catalog/**（新增目录）
   - `input_keys.json`：ABACUS INPUT 参数 key 列表（33 个 keys）
   - `stru_keys.json`：STRU 文件结构 key 列表（6 个 keys）
   - `kpt_keys.json`：KPT 文件相关 key 和模式标识

3. **scenario2abacus/mapping_kb.py**（修改）
   - 从 `key->value` 改为 `keys-only` 结构
   - `required`/`recommended`/`conditional` 改为 `required_keys`/`recommended_keys`/`conditional_keys`
   - `conditional.set` 改为 `conditional_keys.add_keys`
   - `kpt.recommended.kpt_spec` 改为 `kpt.spec`（内部元信息）
   - 移除所有具体 value，只保留 key 名称

4. **scenario2abacus/planner.py**（修改）
   - 只聚合 key 集合，不生成具体 value
   - `plan["pipeline"]["steps"]` 输出 `input_keys`（列表），不再输出 `input_patch`（字典）
   - 移除对具体 value 的依赖（如 `calculation="scf"`）

5. **scenario2abacus/validate.py**（修改）
   - 新增 `load_catalog()`：加载 catalog 文件
   - 新增 `validate_mapping_keys()`：校验 mapping 中的 key 都在 catalog 里

6. **tests/test_key_only.py**（新增）
   - `test_catalog_exists_and_nonempty()`：测试 catalog 存在且非空
   - `test_mapping_keys_are_known()`：测试 mapping keys 全部可识别
   - `test_mapping_structure_is_keys_only()`：测试 mapping 结构是 keys-only
   - `test_planner_outputs_keys_only()`：测试 planner 输出只包含 keys

## 关键数据结构变化

### mapping_kb.py - 从 key->value 改为 keys-only

**旧结构**：
```python
"算能带": {
    "input": {
        "required": {},
        "recommended": {
            "calculation": "nscf",
            "init_chg": "file",
            "out_band": 1,
            "kpoint_file": "KLINES"
        }
    }
}
```

**新结构**：
```python
"算能带": {
    "input": {
        "required_keys": [],
        "recommended_keys": ["calculation", "init_chg", "out_band", "kpoint_file"],
        "conditional_keys": []
    },
    "kpt": {
        "required_keys": [],
        "recommended_keys": [],
        "spec": {
            "filename": "KLINES",
            "mode": "Line"
        }
    }
}
```

### planner.py - 输出 keys-only

**旧输出**：
```python
plan["pipeline"]["steps"] = [
    {
        "id": "band_nscf",
        "input_patch": {
            "calculation": "nscf",
            "init_chg": "file",
            "out_band": 1,
            "kpoint_file": "KLINES"
        }
    }
]
```

**新输出**：
```python
plan["pipeline"]["steps"] = [
    {
        "id": "band_nscf",
        "input_keys": ["calculation", "init_chg", "out_band", "kpoint_file"],
        "kpt_spec": {
            "filename": "KLINES",
            "mode": "Line"
        }
    }
]
```

## 运行方式

### 1. 生成 catalog

```bash
python tools/build_abacus_catalog.py
```

输出：
- `scenario2abacus/catalog/input_keys.json`（33 个 keys）
- `scenario2abacus/catalog/stru_keys.json`（6 个 keys）
- `scenario2abacus/catalog/kpt_keys.json`

### 2. 运行测试

```bash
pytest tests/test_key_only.py -v -q
```

或手动测试：
```bash
python -c "from scenario2abacus.validate import validate_mapping_keys, load_catalog; from scenario2abacus.mapping_kb import MAPPING_KB; catalog = load_catalog(); print(f'Catalog loaded: {len(catalog[\"input_keys\"])} input keys'); is_valid, errors = validate_mapping_keys(MAPPING_KB, raise_on_error=False); print(f'Validation: is_valid={is_valid}, errors={len(errors)}')"
```

### 3. 运行 CLI（生成目录/plan）

```bash
python -m scenario2abacus.cli "计算块体晶体的能带结构" --out run_key_only --no-llm
```

生成的 `plan.json` 中，`pipeline.steps` 将包含 `input_keys`（列表），而不是 `input_patch`（字典）。

## 验证要点

✅ **catalog 存在且非空**：`input_keys.json` 包含 33 个 keys  
✅ **mapping keys 全部可识别**：所有 mapping 中的 key 都在 catalog 中  
✅ **mapping 结构是 keys-only**：只包含 key 名称，不包含具体值  
✅ **planner 输出 keys-only**：`plan["pipeline"]["steps"]` 使用 `input_keys`，不使用 `input_patch`

## 关键改进

1. **权威 catalog**：ABACUS 参数 key 的单一数据源
2. **keys-only mapping**：mapping 只描述需要哪些 key，不指定具体值
3. **planner 只聚合 key**：plan.json 输出 key 列表，不输出具体值
4. **validate 校验**：防止 Cursor/LLM 乱造参数，确保所有 key 都在 catalog 中

