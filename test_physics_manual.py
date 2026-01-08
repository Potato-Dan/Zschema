"""手动测试物理前置条件驱动逻辑"""

import sys
import json
from scenario2abacus.planner import plan_from_valuelist
from scenario2abacus.mapping_kb import apply_effects

def test_band_without_reuse():
    """测试：band + 无 reuse"""
    print("=" * 60)
    print("测试 1: band + 无 reuse")
    print("=" * 60)
    
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：自动（按密度/间距）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    print(f"pipeline.steps 数量: {len(plan['pipeline']['steps'])}")
    for i, step in enumerate(plan['pipeline']['steps'], 1):
        print(f"  步骤 {i}: {step['id']}")
        print(f"    input_patch: {step.get('input_patch', {})}")
        print(f"    kpt_spec: {step.get('kpt_spec', {})}")
    
    # 检查
    steps = plan['pipeline']['steps']
    assert len(steps) == 2, f"应该生成两步，实际：{len(steps)}"
    assert steps[0]['id'] == "prepare_ground_state"
    assert steps[1]['id'] == "band_nscf"
    assert "out_chg" not in steps[0]['input_patch'], "SCF 不应该默认包含 out_chg=1"
    
    print("[OK] 测试通过\n")


def test_band_with_reuse():
    """测试：band + reuse -> 只生成 band_nscf，且 plan.warnings 包含复用基态密度"""
    print("=" * 60)
    print("测试 2: band + reuse")
    print("=" * 60)
    
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：自动（按密度/间距）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(
        valuelist,
        has_ground_state_density=True,
        ground_state_dir="/path/to/ground_state"
    )
    
    print(f"pipeline.steps 数量: {len(plan['pipeline']['steps'])}")
    for i, step in enumerate(plan['pipeline']['steps'], 1):
        print(f"  步骤 {i}: {step['id']}")
        print(f"    input_patch: {step.get('input_patch', {})}")
    print(f"warnings: {plan.get('warnings', [])}")
    
    # 检查
    steps = plan['pipeline']['steps']
    assert len(steps) == 1, f"应该只生成一步，实际：{len(steps)}"
    assert steps[0]['id'] == "band_nscf"
    assert plan['meta']['has_ground_state_density'] == True
    
    # 检查 warnings 包含"复用基态密度"
    warnings = plan.get('warnings', [])
    warning_text = " ".join(warnings)
    assert "复用基态密度" in warning_text, f"应该包含'复用基态密度'警告，实际 warnings: {warnings}"
    
    print("[OK] 测试通过\n")


def test_band_with_export_charge():
    """测试：band + 导出电荷 + 无 reuse"""
    print("=" * 60)
    print("测试 3: band + 导出电荷 + 无 reuse")
    print("=" * 60)
    
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带", "导出结果文件（电荷密度/波函数等）"],
        "k_scheme": "k点：自动（按密度/间距）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    print(f"pipeline.steps 数量: {len(plan['pipeline']['steps'])}")
    for i, step in enumerate(plan['pipeline']['steps'], 1):
        print(f"  步骤 {i}: {step['id']}")
        print(f"    input_patch: {step.get('input_patch', {})}")
    
    # 检查
    steps = plan['pipeline']['steps']
    assert len(steps) == 2, f"应该生成两步，实际：{len(steps)}"
    assert steps[0]['input_patch'].get('out_chg') == 1, "SCF 必须包含 out_chg=1"
    
    print("[OK] 测试通过\n")


def test_band_with_export_charge_and_reuse():
    """测试：band + 导出电荷 + reuse -> 只生成 nscf，不加 out_chg，且 plan.warnings 必须提示产物可能缺失"""
    print("=" * 60)
    print("测试 4: band + 导出电荷 + reuse")
    print("=" * 60)
    
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带", "导出结果文件（电荷密度/波函数等）"],
        "k_scheme": "k点：自动（按密度/间距）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(
        valuelist,
        has_ground_state_density=True,
        ground_state_dir="/path/to/ground_state"
    )
    
    print(f"pipeline.steps 数量: {len(plan['pipeline']['steps'])}")
    for i, step in enumerate(plan['pipeline']['steps'], 1):
        print(f"  步骤 {i}: {step['id']}")
        print(f"    input_patch: {step.get('input_patch', {})}")
    print(f"warnings: {plan.get('warnings', [])}")
    
    # 检查
    steps = plan['pipeline']['steps']
    assert len(steps) == 1, f"应该只生成一步，实际：{len(steps)}"
    assert steps[0]['id'] == "band_nscf"
    # 检查不加 out_chg（因为不存在 prepare_ground_state）
    assert "out_chg" not in steps[0]['input_patch'], "band_nscf 不应该包含 out_chg"
    
    warnings = plan.get('warnings', [])
    warning_text = " ".join(warnings)
    assert "复用基态密度" in warning_text, f"应该包含'复用基态密度'警告，实际 warnings: {warnings}"
    assert "未执行 SCF" in warning_text or "无法新生成" in warning_text, \
        f"应该包含关于未执行 SCF 的警告，实际 warnings: {warnings}"
    
    print("[OK] 测试通过\n")


def test_physics_requires_aggregation():
    """测试：physics.requires 的正确聚合"""
    print("=" * 60)
    print("测试 5: physics.requires 聚合")
    print("=" * 60)
    
    valuelist = {
        "properties": ["算能带", "导出结果文件（电荷密度/波函数等）"]
    }
    
    aggregated = apply_effects(valuelist)
    physics = aggregated.get("physics", {})
    requires = physics.get("requires", {})
    
    print(f"physics.requires: {requires}")
    
    assert requires.get("ground_state_density") == True
    assert requires.get("k_line_path") == True
    assert requires.get("realspace_charge_cube") == True
    
    print("[OK] 测试通过\n")


def test_gamma_only_with_band_conflict():
    """测试：Gamma-only + band => plan.conflicts 非空"""
    print("=" * 60)
    print("测试 6: Gamma-only + band 冲突")
    print("=" * 60)
    
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：只算Γ点（Gamma-only）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    print(f"conflicts: {plan.get('conflicts', [])}")
    
    # 检查 conflicts
    conflicts = plan.get("conflicts", [])
    assert len(conflicts) > 0, f"应该包含冲突，实际 conflicts: {conflicts}"
    
    conflict_messages = [c.get("message", "") for c in conflicts]
    conflict_text = " ".join(conflict_messages)
    assert "Gamma-only" in conflict_text and "KLINES" in conflict_text, \
        f"应该包含 Gamma-only 与 KLINES 的冲突，实际 conflicts: {conflicts}"
    
    print("[OK] 测试通过\n")


if __name__ == "__main__":
    try:
        test_band_without_reuse()
        test_band_with_reuse()
        test_band_with_export_charge()
        test_band_with_export_charge_and_reuse()
        test_physics_requires_aggregation()
        test_gamma_only_with_band_conflict()
        print("=" * 60)
        print("所有测试通过！")
        print("=" * 60)
    except Exception as e:
        print(f"\n[FAIL] 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

