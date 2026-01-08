# 物理前置条件驱动重构总结

## 修改的文件列表

1. **scenario2abacus/mapping_kb.py**
   - 添加 `physics` 字段到 effect 结构
   - 修改 `properties=算能带` 的映射：移除 step1/step2 的 conditional，改为 physics 描述
   - 添加 `properties=导出结果文件` 和 `properties=看静电势` 的 `physics.requires.realspace_charge_cube`
   - 更新 `_empty_effect()` 和 `_merge_effect()` 以支持 physics 聚合

2. **scenario2abacus/planner.py**
   - 修改 `plan_from_valuelist()` 函数签名，添加 `has_ground_state_density` 和 `ground_state_dir` 参数
   - 根据 `physics.requires` 推导步骤（物理前置条件驱动）
   - 根据 `realspace_charge_cube` 决定是否在 SCF 中添加 `out_chg=1`
   - 生成新的 `pipeline.steps` 结构（物理语义命名：`prepare_ground_state`、`band_nscf`）

3. **scenario2abacus/pipeline.py**
   - 修改 `generate()` 函数签名，添加 `has_ground_state_density` 和 `ground_state_dir` 参数
   - 从 `plan["pipeline"]["steps"]` 读取步骤信息

4. **scenario2abacus/param_map.py**
   - 修改 `build_steps()` 以支持从 `plan["pipeline"]["steps"]` 构建 StepSpec
   - 支持 `kpt_spec` 结构（内部字段，不混入 ABACUS 参数层）

5. **scenario2abacus/cli.py**
   - 添加 `--reuse-ground-state <dir>` 参数
   - 将参数传递给 `generate()` 函数

6. **tests/test_physics_driven.py**（新增）
   - 测试 band + 无 reuse：应生成两步，SCF 默认不包含 out_chg=1
   - 测试 band + reuse：只生成一步 band_nscf
   - 测试 band + 导出电荷 + 无 reuse：两步，SCF 必须包含 out_chg=1
   - 测试 band + 导出电荷 + reuse：只生成 nscf，但 plan.warnings 必须提示

## 关键数据结构示例

### properties=算能带 的 physics 部分

```python
"算能带": {
    "input": {
        "required": {},
        "recommended": {
            "calculation": "nscf",
            "init_chg": "file",
            "out_band": 1,
            "kpoint_file": "KLINES"
        },
        "conditional": []
    },
    "kpt": {
        "required": {},
        "recommended": {
            "kpt_spec": {
                "filename": "KLINES",
                "mode": "Line"
            }
        },
        "conditional": []
    },
    "physics": {
        "requires": {
            "ground_state_density": True,
            "k_line_path": True
        },
        "produces": {
            "band_eigenvalues": True
        }
    },
    "note": "能带计算需要基态密度和高对称k路径，由 planner 根据物理前置条件决定是否需要 SCF 步骤"
}
```

### plan["pipeline"]["steps"] 结构

```python
plan["pipeline"]["steps"] = [
    {
        "id": "prepare_ground_state",
        "input_patch": {
            "calculation": "scf",
            "out_chg": 1  # 仅当需要 realspace_charge_cube 时添加
        },
        "kpt_spec": {
            "filename": "KPT",
            "mode": "Mesh"
        }
    },
    {
        "id": "band_nscf",
        "input_patch": {
            "calculation": "nscf",
            "init_chg": "file",
            "out_band": 1,
            "kpoint_file": "KLINES"
        },
        "kpt_spec": {
            "filename": "KLINES",
            "mode": "Line"
        }
    }
]
```

## 核心设计原则

1. **物理前置条件驱动**：
   - 不再硬编码"band 必须两步"
   - 根据 `physics.requires.ground_state_density` 和 `has_ground_state_density` 决定是否需要生成 SCF 步骤

2. **out_chg=1 的条件触发**：
   - 只有当 `physics.requires.realspace_charge_cube == True` 且确实执行了 SCF 时，才在 SCF 的 `input_patch` 中添加 `out_chg=1`
   - 如果用户复用已有 ground state（跳过 SCF），会添加警告

3. **物理语义命名**：
   - 步骤 ID 使用物理语义：`prepare_ground_state`、`band_nscf`
   - 具体落盘 ABACUS 参数仍然是 `calculation=scf`/`nscf`

4. **内部字段与 ABACUS 参数分离**：
   - `kpt_spec` 是内部字段（`filename`、`mode`），不混入 `input`/`kpt` 的 `required`
   - 只有 ABACUS 官方关键字才能写入 `input_patch`

## 运行测试

### 使用 pytest（如果已安装）

```bash
pytest tests/test_physics_driven.py -v
```

### 使用手动测试脚本

```bash
python test_physics_manual.py
```

## CLI 使用示例

### 基本 band 计算（生成两步）

```bash
python -m scenario2abacus.cli "计算块体晶体的能带结构" --out run1 --no-llm
```

### 复用已有基态密度（只生成 band_nscf）

```bash
python -m scenario2abacus.cli "计算块体晶体的能带结构" --out run2 --no-llm --reuse-ground-state /path/to/ground_state
```

### 导出电荷密度（SCF 会自动添加 out_chg=1）

```bash
python -m scenario2abacus.cli "计算块体晶体的能带结构并导出电荷密度" --out run3 --no-llm
```

## 验证要点

✅ **band + 无 reuse**：生成两步（prepare_ground_state + band_nscf），SCF 默认不包含 out_chg=1  
✅ **band + reuse**：只生成一步（band_nscf）  
✅ **band + 导出电荷 + 无 reuse**：两步，SCF 必须包含 out_chg=1  
✅ **band + 导出电荷 + reuse**：只生成 nscf，plan.warnings 包含警告  
✅ **physics.requires 聚合**：多个 properties 的 physics.requires 正确合并（逻辑或）

