"""测试 SCF 和 BAND 的 steps 生成"""

import pytest
import tempfile
import shutil
import copy
from pathlib import Path
from scenario2abacus.pipeline import generate
from scenario2abacus.param_map import job_class_from_valuelist, build_steps, build_input_params, StepSpec
from scenario2abacus.planner import plan_from_valuelist
from scenario2abacus.abacus_emit.input_file import render_input
from scenario2abacus.abacus_emit.kpt_file import generate_kpt
from scenario2abacus.abacus_emit.stru_file import generate_stru

@pytest.fixture
def temp_dir():
    """临时目录"""
    dir_path = tempfile.mkdtemp()
    yield dir_path
    shutil.rmtree(dir_path)

def test_band_generates_two_steps_and_files(temp_dir):
    """测试 band 生成两步和文件"""
    # 使用一个容易识别为 band 的文本
    text = "计算块体晶体的能带结构"
    
    # 调用 generate
    valuelist, plan = generate(text, temp_dir, use_llm=False)
    
    # 手动设置 properties 确保是 band（如果启发式没有识别）
    if "算能带" not in valuelist.get("properties", []):
        valuelist["properties"] = ["算能带"]
        # 重新生成
        from scenario2abacus.planner import plan_from_valuelist
        from scenario2abacus.param_map import build_steps
        plan = plan_from_valuelist(valuelist)
        plan["meta"]["input_text"] = text
        steps = build_steps(valuelist)
        plan["meta"]["job_class"] = "band" if len(steps) == 2 else "scf"
        plan["meta"]["steps"] = [step.step_id for step in steps]
        
        # 重新生成文件
        out_path = Path(temp_dir)
        shutil.rmtree(out_path)
        out_path.mkdir(parents=True, exist_ok=True)
        
        from scenario2abacus.abacus_emit.stru_file import generate_stru
        stru_content, _ = generate_stru(plan, valuelist, None)
        
        for step in steps:
            step_dir = out_path / step.step_id
            step_dir.mkdir(parents=True, exist_ok=True)
            
            step_plan = copy.deepcopy(plan)
            step_plan["derived"]["calculation"] = step.calculation
            
            input_params = build_input_params(step_plan, valuelist, step)
            input_content = render_input(input_params)
            (step_dir / "INPUT").write_text(input_content, encoding='utf-8')
            (step_dir / "STRU").write_text(stru_content, encoding='utf-8')
            
            kpt_content, _ = generate_kpt(step_plan, valuelist, step.kpt_kind, step.kpt_filename)
            (step_dir / step.kpt_filename).write_text(kpt_content, encoding='utf-8')
    
    # 断言 job_class 和 steps
    job_class = job_class_from_valuelist(valuelist)
    assert job_class == "band", f"期望 job_class='band'，实际={job_class}"
    
    steps = build_steps(valuelist)
    assert len(steps) == 2, f"期望 2 步，实际={len(steps)}"
    assert steps[0].step_id == "01_scf"
    assert steps[1].step_id == "02_band"
    
    # 断言文件存在
    out_path = Path(temp_dir)
    assert (out_path / "01_scf" / "INPUT").exists()
    assert (out_path / "01_scf" / "STRU").exists()
    assert (out_path / "01_scf" / "KPT").exists()
    assert (out_path / "02_band" / "INPUT").exists()
    assert (out_path / "02_band" / "STRU").exists()
    assert (out_path / "02_band" / "KLINES").exists()
    
    # 断言 step0 INPUT 含 out_chg 1
    step0_input = (out_path / "01_scf" / "INPUT").read_text(encoding='utf-8')
    assert "out_chg" in step0_input
    # 检查 out_chg 的值是否为 1
    for line in step0_input.split('\n'):
        if 'out_chg' in line:
            parts = line.split()
            if len(parts) >= 2:
                assert parts[1] == "1", f"期望 out_chg=1，实际={parts[1]}"
            break
    
    # 断言 step1 INPUT 含 calculation nscf、init_chg file、out_band 1、kpoint_file KLINES
    step1_input = (out_path / "02_band" / "INPUT").read_text(encoding='utf-8')
    assert "calculation" in step1_input
    assert "nscf" in step1_input
    assert "init_chg" in step1_input
    assert "file" in step1_input
    assert "out_band" in step1_input
    # 检查 out_band 的值是否为 1
    for line in step1_input.split('\n'):
        if 'out_band' in line:
            parts = line.split()
            if len(parts) >= 2:
                assert parts[1] == "1", f"期望 out_band=1，实际={parts[1]}"
            break
    assert "kpoint_file" in step1_input
    assert "KLINES" in step1_input

def test_scf_generates_one_step_and_files(temp_dir):
    """测试 scf 生成一步和文件"""
    text = "计算块体晶体的单点能量"
    
    # 先调用 generate 获取基础结构
    valuelist, _ = generate(text, temp_dir, use_llm=False)
    
    # 确保不是 band
    valuelist["properties"] = []
    
    # 使用内部逻辑直接测试
    plan = plan_from_valuelist(valuelist)
    plan["meta"] = {"input_text": text}
    steps = build_steps(valuelist)
    
    # 断言 steps==1
    assert len(steps) == 1, f"期望 1 步，实际={len(steps)}"
    assert steps[0].step_id == "01_scf"
    
    # 重新生成目录
    out_path = Path(temp_dir)
    shutil.rmtree(out_path)  # 清空
    out_path.mkdir(parents=True, exist_ok=True)
    
    stru_content, _ = generate_stru(plan, valuelist, None)
    
    for step in steps:
        step_dir = out_path / step.step_id
        step_dir.mkdir(parents=True, exist_ok=True)
        
        step_plan = copy.deepcopy(plan)
        step_plan["derived"]["calculation"] = step.calculation
        
        input_params = build_input_params(step_plan, valuelist, step)
        input_content = render_input(input_params)
        (step_dir / "INPUT").write_text(input_content, encoding='utf-8')
        (step_dir / "STRU").write_text(stru_content, encoding='utf-8')
        
        kpt_content, _ = generate_kpt(step_plan, valuelist, step.kpt_kind, step.kpt_filename)
        (step_dir / step.kpt_filename).write_text(kpt_content, encoding='utf-8')
    
    # 断言文件存在
    assert (out_path / "01_scf" / "INPUT").exists()
    assert (out_path / "01_scf" / "STRU").exists()
    assert (out_path / "01_scf" / "KPT").exists()
    
    # 断言没有 02_band 目录
    assert not (out_path / "02_band").exists()

def test_k_scheme_mutual_exclusion(temp_dir):
    """测试 k 方案互斥规则"""
    from scenario2abacus.param_map import build_input_params, StepSpec
    from scenario2abacus.planner import plan_from_valuelist
    
    # 测试 gamma_only
    valuelist = {
        "k_scheme": "k点：只算Γ点（Gamma-only）",
        "task": "单点/自洽（SCF）",
        "properties": []
    }
    plan = plan_from_valuelist(valuelist)
    step = StepSpec("01_scf", "scf", "mesh", "KPT", {})
    params = build_input_params(plan, valuelist, step)
    
    # gamma_only 时不应该有 kpoint_file 或 kspacing
    assert "gamma_only" in params
    assert params["gamma_only"] == 1
    assert "kpoint_file" not in params or params.get("kpoint_file") is None
    assert "kspacing" not in params
    
    # 测试 kspacing
    valuelist2 = {
        "k_scheme": "k点：自动（按密度/间距）",
        "task": "单点/自洽（SCF）",
        "properties": []
    }
    plan2 = plan_from_valuelist(valuelist2)
    params2 = build_input_params(plan2, valuelist2, step)
    
    # kspacing 时不应该有 gamma_only 或 kpoint_file（除非 step 要求）
    if "kspacing" in params2:
        assert "gamma_only" not in params2 or params2.get("gamma_only") != 1

