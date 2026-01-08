"""手动测试 mapping_kb"""

from scenario2abacus.mapping_kb import get_effect, apply_effects, sanitize_effect
from scenario2abacus.planner import plan_from_valuelist

def test_bulk():
    """测试 bulk：input.required 为空但 kpt.recommended 有内容"""
    print("测试 system_form=bulk...")
    effect = get_effect("system_form", "块体晶体/固体（周期）")
    
    assert len(effect["input"]["required"]) == 0, "bulk 的 input.required 应该为空"
    assert "kmesh_fallback" in effect["kpt"]["recommended"], "bulk 应该有 kmesh_fallback"
    print("  [OK] bulk 测试通过")

def test_slab():
    """测试 slab：dip_cor_flag/efield_flag 不在 required"""
    print("测试 system_form=slab...")
    effect = get_effect("system_form", "表面/薄膜（slab）")
    
    assert "dip_cor_flag" not in effect["input"]["required"]
    assert "efield_flag" not in effect["input"]["required"]
    assert len(effect["input"]["conditional"]) > 0, "slab 应该有 conditional"
    assert "vdw_method" not in effect["input"]["required"], "vdW 不属于 slab"
    print("  [OK] slab 测试通过")

def test_band():
    """测试 properties=算能带：pipeline 有两步"""
    print("测试 properties=算能带...")
    effect = get_effect("properties", "算能带")
    
    assert "steps" in effect["pipeline"]["required"]
    steps = effect["pipeline"]["required"]["steps"]
    assert len(steps) == 2
    assert "step2_kpoint_file" in effect["kpt"]["required"]
    assert effect["kpt"]["required"]["step2_kpoint_file"] == "KLINES"
    print("  [OK] band 测试通过")

def test_gamma_only_sanitize():
    """测试 Gamma-only sanitize"""
    print("测试 k_scheme=Gamma-only sanitize...")
    valuelist = {
        "k_scheme": "k点：只算Γ点（Gamma-only）",
        "task": "单点/自洽（SCF）"
    }
    
    aggregated = apply_effects(valuelist)
    sanitized = sanitize_effect(aggregated)
    
    input_req = sanitized["input"]["required"]
    assert "gamma_only" in input_req
    assert input_req["gamma_only"] == 1
    assert "kspacing" not in input_req or input_req.get("kspacing") is None
    assert "kpoint_file" not in input_req or input_req.get("kpoint_file") is None
    print("  [OK] Gamma-only sanitize 测试通过")

def test_soc_relax_conflict():
    """测试 SOC + relax 冲突"""
    print("测试 SOC + relax 冲突...")
    valuelist = {
        "task": "结构优化（relax）",
        "method_options": ["考虑自旋轨道耦合（SOC）"]
    }
    
    plan = plan_from_valuelist(valuelist)
    
    # 应该有 lspinorb
    assert plan["derived"].get("lspinorb") == 1
    
    # 应该有冲突
    assert len(plan["conflicts"]) > 0, "SOC + relax 应该有冲突"
    has_soc_conflict = any(
        "SOC" in str(c.get("message", "")) or "力/应力" in str(c.get("message", ""))
        for c in plan["conflicts"]
    )
    assert has_soc_conflict, "应该有 SOC 冲突消息"
    print("  [OK] SOC + relax 冲突测试通过")

def test_band_pipeline():
    """测试 band 的 pipeline effects"""
    print("测试 band pipeline effects...")
    valuelist = {
        "properties": ["算能带"],
        "task": "单点/自洽（SCF）"
    }
    
    aggregated = apply_effects(valuelist)
    
    assert "steps" in aggregated["pipeline"]["required"]
    steps = aggregated["pipeline"]["required"]["steps"]
    assert len(steps) == 2
    assert "step2_kpoint_file" in aggregated["kpt"]["required"]
    print("  [OK] band pipeline 测试通过")

if __name__ == "__main__":
    print("=" * 60)
    print("Mapping KB 功能测试")
    print("=" * 60)
    
    try:
        test_bulk()
        test_slab()
        test_band()
        test_gamma_only_sanitize()
        test_soc_relax_conflict()
        test_band_pipeline()
        
        print("\n" + "=" * 60)
        print("所有测试通过！")
        print("=" * 60)
    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()

