# 物理前置条件驱动"浓缩修改"总结

## 修改的文件列表

1. **scenario2abacus/mapping_kb.py**
   - ✅ `properties=算能带` 已正确：只表达 physics，不写 step1/step2 条件
   - ✅ 已移除对 `out_chg=1` 的硬依赖
   - ✅ 只提供 band_nscf 的 ABACUS 参数补丁（不包含 out_chg）

2. **scenario2abacus/planner.py**
   - ✅ 永远生成 band_nscf step（如果选择了算能带）
   - ✅ 根据 `has_ground_state_density` 决定是否插入 `prepare_ground_state`
   - ✅ `out_chg=1` 只由 `need_charge_cube` 触发，且仅在存在 SCF step 时添加
   - ✅ 检查 Gamma-only 与 k_line_path 的冲突

3. **tests/test_physics_driven.py**
   - ✅ 更新所有测试用例以符合新要求

4. **test_physics_manual.py**
   - ✅ 更新手动测试脚本，添加 Gamma-only 冲突测试

## 关键修改点

### 1. mapping_kb.py - properties=算能带

**当前结构**（已正确）：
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
        "conditional": []  # 无 step1/step2 条件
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
    }
}
```

**禁止出现**：
- ❌ `input.conditional.when.step`
- ❌ `step2_kind`/`step2_kpoint_file`/`step2_calculation` 等伪 ABACUS 参数

### 2. planner.py - 物理前置条件驱动

**核心逻辑**：

1. **永远生成 band_nscf step**（如果选择了算能带）：
   ```python
   if "算能带" in valuelist.get("properties", []):
       # 从 input.recommended 提取参数
       step_band = {
           "id": "band_nscf",
           "input_patch": {...},
           "kpt_spec": {...}
       }
       pipeline_steps.append(step_band)
   ```

2. **根据 has_ground_state_density 决定是否插入 prepare_ground_state**：
   ```python
   if needs_ground_state and not has_ground_state_density:
       # 插入 prepare_ground_state
       pipeline_steps.insert(0, step_scf)
   elif needs_ground_state and has_ground_state_density:
       # 复用模式：添加警告
       plan["warnings"].append("复用基态密度：请确保复用目录存在可用的密度/重启文件...")
   ```

3. **out_chg=1 的条件触发**：
   ```python
   need_charge_cube = (
       "导出结果文件（电荷密度/波函数等）" in properties or
       "看静电势/电势分布" in properties
   )
   
   if need_charge_cube and exists_prepare_ground_state:
       step_scf["input_patch"]["out_chg"] = 1
   elif need_charge_cube and not exists_prepare_ground_state:
       plan["warnings"].append("本次未执行 SCF，无法新生成电荷密度/电势 cube...")
   ```

4. **Gamma-only 与 k_line_path 冲突检测**：
   ```python
   if k_scheme == "k点：只算Γ点（Gamma-only）" and needs_k_line_path:
       plan["conflicts"].append({
           "type": "Gamma_only_with_band",
           "message": "Gamma-only 无法生成 KLINES 能带路径（需要线性k路径）"
       })
   ```

## 测试验证

### 测试用例 A：band + 无 reuse
- ✅ steps 包含 `prepare_ground_state` + `band_nscf`
- ✅ 默认 SCF 不含 `out_chg=1`

### 测试用例 B：band + --reuse-ground-state
- ✅ 只生成 `band_nscf`
- ✅ `plan.warnings` 包含"复用基态密度"

### 测试用例 C：band + 导出电荷 + 无 reuse
- ✅ SCF step 必须包含 `out_chg=1`

### 测试用例 D：band + 导出电荷 + reuse
- ✅ 不加 `out_chg`
- ✅ `plan.warnings` 提示产物可能缺失

### 测试用例 E：Gamma-only + band
- ✅ `plan.conflicts` 非空，包含 Gamma-only 与 KLINES 的冲突

## 运行测试

### 使用手动测试脚本

```bash
python test_physics_manual.py
```

### 使用 pytest（如果已安装）

```bash
pytest tests/test_physics_driven.py -v -q
```

## 验证结果

✅ **所有测试通过**：
- band + 无 reuse：生成两步，SCF 默认不包含 out_chg=1
- band + reuse：只生成一步 band_nscf，warnings 包含"复用基态密度"
- band + 导出电荷 + 无 reuse：两步，SCF 包含 out_chg=1
- band + 导出电荷 + reuse：只生成 nscf，warnings 提示产物可能缺失
- Gamma-only + band：conflicts 包含冲突信息

## 关键改进

1. **移除硬编码**：不再默认写死"band 必须两步"
2. **物理前置条件驱动**：根据 `physics.requires` 和 `has_ground_state_density` 动态决定步骤
3. **out_chg=1 条件触发**：只由"需要实空间产物"触发，且仅在存在 SCF step 时添加
4. **冲突检测**：Gamma-only 与 k_line_path 的冲突自动检测并提示

