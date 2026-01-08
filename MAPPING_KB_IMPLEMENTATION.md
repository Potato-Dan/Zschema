# 映射层重构实现总结

## 1. 新增/修改的文件列表

### 新增
- `scenario2abacus/mapping_kb.py` - 映射知识库核心模块
- `tests/test_mapping_kb.py` - 映射知识库测试

### 修改
- `scenario2abacus/planner.py` - 重构为使用 mapping_kb
- `scenario2abacus/param_map.py` - build_steps 添加 plan 参数（向后兼容）
- `tests/test_end2end.py` - 更新 SOC+relax 冲突测试

## 2. mapping_kb.py 核心数据结构示例

### 示例 1: task="单点/自洽（SCF）"
```python
{
  "input": {
    "required": {"calculation": "scf"},
    "recommended": {"scf_thr": 1e-7, "scf_nmax": 100},
    "conditional": []
  },
  "kpt": {"required": {}, "recommended": {}, "conditional": []},
  "stru": {"required": {}, "recommended": {}, "conditional": []},
  "pipeline": {"required": {}, "recommended": {}, "conditional": []},
  "note": "单点计算，不涉及结构优化"
}
```

### 示例 2: properties="算能带"
```python
{
  "input": {
    "required": {},
    "recommended": {},
    "conditional": [
      {"when": {"step": "step1"}, "set": {"out_chg": 1}, "note": "第一步 SCF 需要输出电荷密度"},
      {"when": {"step": "step2"}, "set": {"calculation": "nscf", "init_chg": "file", "out_band": 1}, "note": "第二步 NSCF 计算能带"}
    ]
  },
  "kpt": {
    "required": {"step2_kpoint_file": "KLINES", "step2_kind": "klines"},
    "recommended": {},
    "conditional": []
  },
  "pipeline": {
    "required": {"steps": ["01_scf", "02_band"], "step2_calculation": "nscf"},
    "recommended": {},
    "conditional": []
  },
  "note": "能带计算需要两步：SCF + NSCF，第二步需要 KLINES 文件"
}
```

### 示例 3: system_form="块体晶体/固体（周期）"
```python
{
  "input": {
    "required": {},  # 空是合法的
    "recommended": {},
    "conditional": []
  },
  "kpt": {
    "required": {},
    "recommended": {"kmesh_fallback": [4, 4, 4]},  # 影响 KPT fallback
    "conditional": []
  },
  "note": "块体晶体，不直接影响 INPUT，但影响默认 k 网格（4x4x4）"
}
```

## 3. 运行测试

```bash
# 手动测试
python test_mapping_manual.py

# pytest 测试（需要安装 pytest）
pytest tests/test_mapping_kb.py -v -q
pytest tests/test_end2end.py -v -q
```

## 4. 关键实现点

- ✅ **effects 结构**：input/kpt/stru/pipeline 四个影响面
- ✅ **required/recommended/conditional**：区分强制/推荐/条件
- ✅ **bulk 的 input.required 为空合法**：影响在 kpt.recommended
- ✅ **slab 的 dip_cor_flag/efield_flag 不在 required**：在 conditional
- ✅ **vdW 不属于 slab**：由 method_options 决定
- ✅ **band 的 pipeline.required 有两步**：steps + step2 参数
- ✅ **Gamma-only sanitize**：互斥规则自动处理
- ✅ **SOC + relax 冲突检测**：plan.json 包含 conflicts

## 5. 验证结果

- ✅ band 生成两步目录（01_scf, 02_band）
- ✅ 02_band/INPUT 包含 calculation=nscf, init_chg=file, out_band=1, kpoint_file=KLINES
- ✅ plan.json 包含 steps, step2_calculation, step2_kpoint_file
- ✅ SOC + relax 冲突检测正常工作

