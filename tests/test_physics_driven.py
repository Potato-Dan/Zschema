"""测试物理前置条件驱动的步骤生成"""

import pytest
import json
import tempfile
import shutil
from pathlib import Path
from scenario2abacus.pipeline import generate
from scenario2abacus.planner import plan_from_valuelist


def test_band_without_reuse_generates_two_steps():
    """测试：band + 无 reuse -> 应生成两步（prepare_ground_state + band_nscf），且 SCF 默认不包含 out_chg=1"""
    with tempfile.TemporaryDirectory() as tmpdir:
        valuelist = {
            "system_form": "块体晶体/固体（周期）",
            "task": "单点/自洽（SCF）",
            "properties": ["算能带"],
            "k_scheme": "k点：自动（按密度/间距）",
            "method_options": [],
            "structure_source": "我直接给晶格参数+原子坐标"
        }
        
        plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
        
        # 检查 pipeline.steps
        steps = plan.get("pipeline", {}).get("steps", [])
        assert len(steps) == 2, f"应该生成两步，实际：{len(steps)}"
        
        # 检查第一步：prepare_ground_state
        step1 = steps[0]
        assert step1["id"] == "prepare_ground_state"
        assert step1["input_patch"]["calculation"] == "scf"
        # 默认不包含 out_chg=1（因为没有选择导出电荷密度）
        assert "out_chg" not in step1["input_patch"], "SCF 步骤不应该默认包含 out_chg=1"
        
        # 检查第二步：band_nscf
        step2 = steps[1]
        assert step2["id"] == "band_nscf"
        assert step2["input_patch"]["calculation"] == "nscf"
        assert step2["input_patch"]["init_chg"] == "file"
        assert step2["input_patch"]["out_band"] == 1
        assert step2["input_patch"]["kpoint_file"] == "KLINES"
        assert step2["kpt_spec"]["filename"] == "KLINES"
        assert step2["kpt_spec"]["mode"] == "Line"


def test_band_with_reuse_generates_one_step():
    """测试：band + --reuse-ground-state -> 只生成 band_nscf 一步（不生成 SCF），且 plan.warnings 包含"复用基态密度""""
    with tempfile.TemporaryDirectory() as tmpdir:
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
        
        # 检查 pipeline.steps
        steps = plan.get("pipeline", {}).get("steps", [])
        assert len(steps) == 1, f"应该只生成一步，实际：{len(steps)}"
        
        # 检查只有 band_nscf
        step1 = steps[0]
        assert step1["id"] == "band_nscf"
        assert step1["input_patch"]["calculation"] == "nscf"
        
        # 检查 meta
        assert plan["meta"]["has_ground_state_density"] == True
        assert plan["meta"]["ground_state_dir"] == "/path/to/ground_state"
        
        # 检查 warnings 包含"复用基态密度"
        warnings = plan.get("warnings", [])
        warning_text = " ".join(warnings)
        assert "复用基态密度" in warning_text, f"应该包含'复用基态密度'警告，实际 warnings: {warnings}"


def test_band_with_export_charge_generates_two_steps_with_out_chg():
    """测试：band + 导出电荷 + 无 reuse -> 两步，且 SCF 必须包含 out_chg=1"""
    with tempfile.TemporaryDirectory() as tmpdir:
        valuelist = {
            "system_form": "块体晶体/固体（周期）",
            "task": "单点/自洽（SCF）",
            "properties": ["算能带", "导出结果文件（电荷密度/波函数等）"],
            "k_scheme": "k点：自动（按密度/间距）",
            "method_options": [],
            "structure_source": "我直接给晶格参数+原子坐标"
        }
        
        plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
        
        # 检查 pipeline.steps
        steps = plan.get("pipeline", {}).get("steps", [])
        assert len(steps) == 2, f"应该生成两步，实际：{len(steps)}"
        
        # 检查第一步：prepare_ground_state（必须包含 out_chg=1）
        step1 = steps[0]
        assert step1["id"] == "prepare_ground_state"
        assert step1["input_patch"]["calculation"] == "scf"
        assert step1["input_patch"]["out_chg"] == 1, "SCF 步骤必须包含 out_chg=1（因为选择了导出电荷密度）"
        
        # 检查第二步：band_nscf
        step2 = steps[1]
        assert step2["id"] == "band_nscf"


def test_band_with_export_charge_and_reuse_shows_warning():
    """测试：band + 导出电荷 + reuse -> 只生成 nscf，不加 out_chg，且 plan.warnings 必须提示产物可能缺失"""
    with tempfile.TemporaryDirectory() as tmpdir:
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
        
        # 检查 pipeline.steps（只有一步）
        steps = plan.get("pipeline", {}).get("steps", [])
        assert len(steps) == 1, f"应该只生成一步，实际：{len(steps)}"
        assert steps[0]["id"] == "band_nscf"
        # 检查不加 out_chg（因为不存在 prepare_ground_state）
        assert "out_chg" not in steps[0]["input_patch"], "band_nscf 不应该包含 out_chg"
        
        # 检查 warnings（必须包含关于未执行 SCF 和产物可能缺失的警告）
        warnings = plan.get("warnings", [])
        warning_text = " ".join(warnings)
        assert "复用基态密度" in warning_text, f"应该包含'复用基态密度'警告，实际 warnings: {warnings}"
        assert "未执行 SCF" in warning_text or "无法新生成" in warning_text, \
            f"应该包含关于未执行 SCF 的警告，实际 warnings: {warnings}"


def test_scf_only_generates_one_step():
    """测试：普通 SCF 计算 -> 只生成一步 prepare_ground_state"""
    with tempfile.TemporaryDirectory() as tmpdir:
        valuelist = {
            "system_form": "块体晶体/固体（周期）",
            "task": "单点/自洽（SCF）",
            "properties": [],
            "k_scheme": "k点：自动（按密度/间距）",
            "method_options": [],
            "structure_source": "我直接给晶格参数+原子坐标"
        }
        
        plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
        
        # 检查 pipeline.steps
        steps = plan.get("pipeline", {}).get("steps", [])
        assert len(steps) == 1, f"应该只生成一步，实际：{len(steps)}"
        
        # 检查步骤
        step1 = steps[0]
        assert step1["id"] == "prepare_ground_state"
        assert step1["input_patch"]["calculation"] == "scf"


def test_physics_requires_aggregation():
    """测试：physics.requires 的正确聚合"""
    from scenario2abacus.mapping_kb import apply_effects
    
    # 测试：算能带 + 导出电荷密度
    valuelist = {
        "properties": ["算能带", "导出结果文件（电荷密度/波函数等）"]
    }
    
    aggregated = apply_effects(valuelist)
    physics = aggregated.get("physics", {})
    requires = physics.get("requires", {})
    
    # 应该同时需要 ground_state_density 和 realspace_charge_cube
    assert requires.get("ground_state_density") == True, "算能带需要 ground_state_density"
    assert requires.get("k_line_path") == True, "算能带需要 k_line_path"
    assert requires.get("realspace_charge_cube") == True, "导出电荷密度需要 realspace_charge_cube"


def test_gamma_only_with_band_conflict():
    """测试：Gamma-only + band => plan.conflicts 非空"""
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：只算Γ点（Gamma-only）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    # 检查 conflicts
    conflicts = plan.get("conflicts", [])
    assert len(conflicts) > 0, f"应该包含冲突，实际 conflicts: {conflicts}"
    
    conflict_messages = [c.get("message", "") for c in conflicts]
    conflict_text = " ".join(conflict_messages)
    assert "Gamma-only" in conflict_text and "KLINES" in conflict_text, \
        f"应该包含 Gamma-only 与 KLINES 的冲突，实际 conflicts: {conflicts}"

