# 耦合解释功能实现总结

## 修改的文件列表

1. **scenario2abacus/mapping_kb.py**（修改）
   - 将 `note` 字段升级为 `note_items` 列表结构
   - 为关键 value 添加耦合解释 note_items：
     - `properties=算能带`：requires（ground_state_density, k_line_path）+ coupling（keys）
     - `properties=算态密度（DOS/PDOS）`：requires + coupling
     - `k_scheme=Gamma-only`：tip
     - `system_form=slab`：coupling（常见配置）
     - `system_form=分子/团簇（非周期）`：coupling（Gamma-only + symmetry）
     - `method_options=SOC`：tip（冲突由 validate 生成）
   - `_merge_effect` 函数增加 note_items 合并逻辑（按 id 去重）

2. **scenario2abacus/planner.py**（修改）
   - 新增 `_merge_note_items()`：合并所有 note_items，去重并排序
   - 新增 `_render_note_text()`：将 note_items 渲染为人类可读文本
   - `plan_from_valuelist` 输出 `plan["notes"]` 和 `plan["note_text"]`
   - 排序规则：conflict > coupling > requires > tip

3. **scenario2abacus/validate.py**（修改）
   - 新增 `generate_coupling_notes()`：生成耦合解释 note_items
   - 检测 Gamma-only 与算能带的冲突
   - 检测 SOC 与 relax/cell-relax/MD 的冲突

4. **tests/test_notes_coupling.py**（新增）
   - `test_gamma_only_with_band_conflict_note()`：测试 Gamma-only 与算能带的冲突 note
   - `test_slab_coupling_notes()`：测试 slab 的耦合解释 note
   - `test_notes_deduplication_and_sorting()`：测试 notes 去重与排序
   - `test_band_requires_notes()`：测试算能带的 requires note
   - `test_note_text_rendering()`：测试 note_text 渲染

## plan.json 的 notes 示例

### 示例 1：Gamma-only + 算能带（冲突）

```json
{
  "notes": [
    {
      "id": "gamma_only_conflict_with_band",
      "type": "conflict",
      "message": "Gamma-only 与能带计算冲突：Gamma-only 只有 Γ 点，无法提供线性 k 路径，需要切换到 Line(KLINES) 模式",
      "because": ["Gamma-only 只有 Γ 点，无法提供线性 k 路径"]
    },
    {
      "id": "band_requires_ground_state_density",
      "type": "requires",
      "message": "能带计算需要基态密度作为输入",
      "because": ["NSCF band 计算依赖已收敛的基态电荷密度"],
      "needs": ["ground_state_density"]
    },
    {
      "id": "band_requires_k_line_path",
      "type": "requires",
      "message": "能带计算需要高对称 k 路径",
      "because": ["能带结构沿高对称路径计算"],
      "needs": ["k_line_path"]
    }
  ]
}
```

### 示例 2：slab 体系（耦合解释）

```json
{
  "notes": [
    {
      "id": "slab_coupling_common",
      "type": "coupling",
      "message": "slab 体系常见需要对称性关闭、偶极修正、可能考虑 vdW",
      "because": ["表面体系通常需要关闭对称性，非对称 slab 需要偶极修正，vdW 对表面体系重要"],
      "adds_keys": ["symmetry", "dip_cor_flag", "vdw_method", "efield_flag"]
    }
  ]
}
```

### 示例 3：算能带（requires + coupling）

```json
{
  "notes": [
    {
      "id": "band_requires_ground_state_density",
      "type": "requires",
      "message": "能带计算需要基态密度作为输入",
      "because": ["NSCF band 计算依赖已收敛的基态电荷密度"],
      "needs": ["ground_state_density"]
    },
    {
      "id": "band_requires_k_line_path",
      "type": "requires",
      "message": "能带计算需要高对称 k 路径",
      "because": ["能带结构沿高对称路径计算"],
      "needs": ["k_line_path"]
    },
    {
      "id": "band_coupling_keys",
      "type": "coupling",
      "message": "能带计算会涉及多个 INPUT 参数",
      "because": ["NSCF band 需要从基态读取电荷密度，并输出能带结果"],
      "adds_keys": ["kpoint_file", "out_band", "init_chg", "calculation"]
    }
  ]
}
```

## note_items 结构说明

每个 note_item 包含：
- `id`：稳定唯一标识符（用于去重）
- `type`：类型（conflict/coupling/requires/tip）
- `message`：一句短解释
- `because`（可选）：触发原因列表
- `adds_keys`（可选）：因此会加入的 ABACUS INPUT key 列表（只列 key，不给 value）
- `needs`（可选）：物理前置条件列表（ground_state_density/k_line_path 等）

## 运行测试

```bash
pytest tests/test_notes_coupling.py -v -q
```

或手动测试：
```bash
python test_notes_manual.py
```

## 验证结果

✅ **note_items 结构**：所有关键 value 都有耦合解释 note_items  
✅ **去重功能**：按 id 去重，避免重复  
✅ **排序功能**：conflict > coupling > requires > tip  
✅ **冲突检测**：Gamma-only 与算能带、SOC 与 relax 的冲突都有 note  
✅ **耦合解释**：slab、molecule、band 的耦合原因都有说明  
✅ **adds_keys**：只包含 key 名称，不包含具体值

