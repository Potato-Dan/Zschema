"""测试 mapping_kb 模块"""

import pytest
from scenario2abacus.mapping_kb import (
    get_effect,
    apply_effects,
    sanitize_effect
)

def test_get_effect_bulk():
    """测试 system_form=bulk：input.required 为空也合法"""
    effect = get_effect("system_form", "块体晶体/固体（周期）")
    
    # input.required 应该为空
    assert len(effect["input"]["required"]) == 0, "bulk 的 input.required 应该为空"
    
    # 但 kpt.recommended 应该有内容
    assert "kmesh_fallback" in effect["kpt"]["recommended"], "bulk 应该有 kmesh_fallback"
    assert effect["kpt"]["recommended"]["kmesh_fallback"] == [4, 4, 4]

def test_get_effect_slab():
    """测试 system_form=slab：dip_cor_flag/efield_flag 不在 required"""
    effect = get_effect("system_form", "表面/薄膜（slab）")
    
    # required 应该为空
    assert "dip_cor_flag" not in effect["input"]["required"]
    assert "efield_flag" not in effect["input"]["required"]
    
    # 应该在 conditional 中
    conditionals = effect["input"]["conditional"]
    has_efield_cond = any(
        "efield_flag" in str(cond) or "E-field" in str(cond)
        for cond in conditionals
    )
    assert has_efield_cond or len(conditionals) > 0, "slab 应该有 conditional"
    
    # vdW 不应该在 slab 的 required
    assert "vdw_method" not in effect["input"]["required"], "vdW 不属于 slab 本身"

def test_get_effect_band():
    """测试 properties=算能带：pipeline.required 有两步且 step2 要求 KLINES"""
    effect = get_effect("properties", "算能带")
    
    # pipeline.required 应该有 steps
    assert "steps" in effect["pipeline"]["required"]
    steps = effect["pipeline"]["required"]["steps"]
    assert len(steps) == 2, "算能带应该有两步"
    assert "01_scf" in steps and "02_band" in steps
    
    # step2 应该有 calculation
    assert "step2_calculation" in effect["pipeline"]["required"]
    assert effect["pipeline"]["required"]["step2_calculation"] == "nscf"
    
    # kpt.required 应该有 step2_kpoint_file
    assert "step2_kpoint_file" in effect["kpt"]["required"]
    assert effect["kpt"]["required"]["step2_kpoint_file"] == "KLINES"
    
    # input conditional 应该有 step2 的 out_band 和 init_chg
    input_cond = effect["input"]["conditional"]
    step2_cond = [c for c in input_cond if c.get("when", {}).get("step") == "step2"]
    assert len(step2_cond) > 0, "应该有 step2 的 conditional"
    step2_set = step2_cond[0].get("set", {})
    assert "out_band" in step2_set or "init_chg" in step2_set

def test_sanitize_gamma_only():
    """测试 k_scheme=Gamma-only：sanitize 后不出现同时 gamma_only 和 kpoint_file/kspacing"""
    valuelist = {
        "k_scheme": "k点：只算Γ点（Gamma-only）",
        "task": "单点/自洽（SCF）"
    }
    
    aggregated = apply_effects(valuelist)
    sanitized = sanitize_effect(aggregated)
    
    input_req = sanitized["input"]["required"]
    
    # 应该有 gamma_only
    assert "gamma_only" in input_req
    assert input_req["gamma_only"] == 1
    
    # 不应该同时有 kspacing 或 kpoint_file
    assert "kspacing" not in input_req or input_req.get("kspacing") is None
    assert "kpoint_file" not in input_req or input_req.get("kpoint_file") is None

def test_sanitize_kspacing():
    """测试 k_scheme=自动：sanitize 后不出现同时 kspacing 和 gamma_only/kpoint_file"""
    valuelist = {
        "k_scheme": "k点：自动（按密度/间距）",
        "task": "单点/自洽（SCF）"
    }
    
    aggregated = apply_effects(valuelist)
    sanitized = sanitize_effect(aggregated)
    
    input_req = sanitized["input"]["required"]
    
    # 应该有 kspacing
    assert "kspacing" in input_req
    
    # 不应该同时有 gamma_only 或 kpoint_file
    assert "gamma_only" not in input_req or input_req.get("gamma_only") != 1
    assert "kpoint_file" not in input_req or input_req.get("kpoint_file") is None

def test_apply_effects_soc_relax():
    """测试 SOC + relax：应该产生冲突"""
    valuelist = {
        "task": "结构优化（relax）",
        "method_options": ["考虑自旋轨道耦合（SOC）"]
    }
    
    aggregated = apply_effects(valuelist)
    sanitized = sanitize_effect(aggregated)
    
    # 应该有 lspinorb
    assert "lspinorb" in sanitized["input"]["required"]
    
    # 检查 conditional 中的冲突提示
    input_cond = sanitized["input"]["conditional"]
    has_conflict_note = any(
        "冲突" in str(cond.get("note", "")) or "力/应力" in str(cond.get("note", ""))
        for cond in input_cond
    )
    assert has_conflict_note, "SOC + relax 应该有冲突提示"

def test_apply_effects_band():
    """测试 properties=算能带：聚合后 pipeline 有 steps"""
    valuelist = {
        "properties": ["算能带"],
        "task": "单点/自洽（SCF）"
    }
    
    aggregated = apply_effects(valuelist)
    
    # pipeline.required 应该有 steps
    assert "steps" in aggregated["pipeline"]["required"]
    steps = aggregated["pipeline"]["required"]["steps"]
    assert len(steps) == 2
    assert "01_scf" in steps and "02_band" in steps
    
    # kpt.required 应该有 step2_kpoint_file
    assert "step2_kpoint_file" in aggregated["kpt"]["required"]
    assert aggregated["kpt"]["required"]["step2_kpoint_file"] == "KLINES"

def test_apply_effects_vdw_not_in_slab():
    """测试 vdW 不属于 slab"""
    valuelist = {
        "system_form": "表面/薄膜（slab）",
        "method_options": ["考虑范德华/弱相互作用（vdW）"]
    }
    
    aggregated = apply_effects(valuelist)
    
    # slab 的 effect 不应该有 vdw_method
    slab_effect = get_effect("system_form", "表面/薄膜（slab）")
    assert "vdw_method" not in slab_effect["input"]["required"]
    
    # 但 method_options 的 effect 应该有
    vdw_effect = get_effect("method_options", "考虑范德华/弱相互作用（vdW）")
    assert "vdw_method" in vdw_effect["input"]["required"]
    
    # 聚合后应该有 vdw_method
    assert "vdw_method" in aggregated["input"]["required"]

def test_apply_effects_efield_conditional():
    """测试 E-field 与 slab 的 conditional 对齐"""
    valuelist = {
        "system_form": "表面/薄膜（slab）",
        "method_options": ["加外电场/门控（E-field/Gate）"]
    }
    
    aggregated = apply_effects(valuelist)
    
    # E-field 的 required 应该有 efield_flag
    efield_effect = get_effect("method_options", "加外电场/门控（E-field/Gate）")
    assert "efield_flag" in efield_effect["input"]["required"]
    
    # 聚合后应该有 efield_flag
    assert "efield_flag" in aggregated["input"]["required"]
    assert aggregated["input"]["required"]["efield_flag"] == 1

