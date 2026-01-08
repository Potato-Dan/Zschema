"""对外入口：generate(B, out_dir, use_llm=True) -> 写入目录并返回 (valuelist, plan)"""

import os
import json
import copy
from typing import Dict, Any, Optional, Tuple
from pathlib import Path

from .schema import get_all_slots
from .recall import recall_all_candidates
from .llm_select import llm_select
from .heuristic_select import heuristic_select
from .normalize import normalize_valuelist
from .validate import validate_valuelist
from .planner import plan_from_valuelist
from .param_map import build_steps, build_input_params
from .abacus_emit.input_file import render_input
from .abacus_emit.stru_file import generate_stru
from .abacus_emit.kpt_file import generate_kpt

def generate(
    text: str,
    out_dir: str,
    use_llm: bool = True,
    llm_func=None,
    structure_file: Optional[str] = None,
    has_ground_state_density: bool = False,
    ground_state_dir: Optional[str] = None
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    主流程：从自然语言文本生成 ABACUS 输入目录
    
    Args:
        text: 自然语言输入文本
        out_dir: 输出目录路径
        use_llm: 是否使用 LLM（默认 True）
        llm_func: LLM 调用函数（如果 use_llm=True 但未提供，会回退到启发式）
        structure_file: 用户提供的结构文件路径（可选）
        has_ground_state_density: 是否已有可用的基态密度/势（默认 False）
        ground_state_dir: 基态密度目录路径（可选）
    
    Returns:
        (valuelist, plan) 元组
    """
    # 1. 召回候选
    candidates = recall_all_candidates(text, top_k=8)
    
    # 2. 选择值
    if use_llm and llm_func:
        valuelist = llm_select(text, candidates, llm_func)
        if valuelist is None:
            # LLM 失败，回退到启发式
            valuelist = heuristic_select(text, candidates)
    else:
        valuelist = heuristic_select(text, candidates)
    
    # 3. 归一化
    valuelist = normalize_valuelist(valuelist)
    
    # 4. 校验
    is_valid, warnings = validate_valuelist(valuelist)
    if not is_valid:
        # 将警告添加到后续的 plan 中
        pass
    
    # 5. 生成计划（使用传入的 has_ground_state_density 和 ground_state_dir）
    plan = plan_from_valuelist(valuelist, has_ground_state_density=has_ground_state_density, ground_state_dir=ground_state_dir)
    plan["warnings"].extend(warnings)
    plan["meta"]["input_text"] = text

    # 6. 构建 steps（从 plan["pipeline"]["steps"] 获取）
    steps = build_steps(valuelist, plan)
    plan["meta"]["job_class"] = "band" if len(steps) == 2 else "scf"
    plan["meta"]["steps"] = [step.step_id for step in steps]

    # 7. 生成根目录文件（valuelist.json 和 plan.json）
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    valuelist_json = json.dumps(valuelist, ensure_ascii=False, indent=2)
    (out_path / "valuelist.json").write_text(valuelist_json, encoding='utf-8')
    
    # 8. 为每个 step 生成子目录
    stru_content, stru_metadata = generate_stru(plan, valuelist, structure_file)
    if stru_metadata.get("warning"):
        plan["warnings"].append(stru_metadata["warning"])
    
    for step in steps:
        step_dir = out_path / step.step_id
        step_dir.mkdir(parents=True, exist_ok=True)
        
        # 为每个 step 构造 step_plan（deepcopy + 覆盖）
        step_plan = copy.deepcopy(plan)
        step_plan["derived"]["calculation"] = step.calculation
        
        # 构建 INPUT 参数
        input_params = build_input_params(step_plan, valuelist, step)
        
        # 生成 INPUT
        input_content = render_input(input_params)
        (step_dir / "INPUT").write_text(input_content, encoding='utf-8')
        
        # 生成 STRU（每个 step 都复制一份）
        (step_dir / "STRU").write_text(stru_content, encoding='utf-8')
        
        # 生成 KPT/KLINES
        kpt_content, kpt_optional = generate_kpt(step_plan, valuelist, step.kpt_kind, step.kpt_filename)
        (step_dir / step.kpt_filename).write_text(kpt_content, encoding='utf-8')
        
        if kpt_optional:
            plan["warnings"].append(f"{step.step_id}: {step.kpt_filename} 文件是可选的（使用 kspacing），但已生成作为参考")
        
        # 如果是 klines，添加警告
        if step.kpt_kind == "klines":
            plan["warnings"].append(f"{step.step_id}: KLINES 是占位符，请替换为真实的高对称路径")
    
    # 保存 plan.json（在根目录）
    plan_json = json.dumps(plan, ensure_ascii=False, indent=2)
    (out_path / "plan.json").write_text(plan_json, encoding='utf-8')
    
    return valuelist, plan

