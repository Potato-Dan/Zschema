"""从 valuelist -> plan.json：使用 mapping_kb 生成执行计划"""

from typing import Dict, Any, List, Optional
from .mapping_kb import apply_effects, sanitize_effect, get_effect, _evaluate_condition
from .validate import generate_coupling_notes

def plan_from_valuelist(valuelist: Dict[str, Any], has_ground_state_density: bool = False, ground_state_dir: Optional[str] = None) -> Dict[str, Any]:
    """
    从 valuelist 生成执行计划（基于 mapping_kb，物理前置条件驱动）
    
    Args:
        valuelist: 值列表
        has_ground_state_density: 是否已有可用的基态密度/势（默认 False）
        ground_state_dir: 基态密度目录路径（可选）
    
    Returns:
        plan 字典，包含：
        - derived: 推导出的参数
        - defaults: 默认参数
        - warnings: 警告信息
        - conflicts: 冲突信息
        - meta: 元数据
        - pipeline: 流程步骤（物理语义命名）
    """
    plan = {
        "derived": {},
        "defaults": {},
        "warnings": [],
        "conflicts": [],
        "meta": valuelist.get("meta", {}),  # 保留已有 meta
        "pipeline": {"steps": []}
    }
    
    # 设置 meta
    plan["meta"]["has_ground_state_density"] = has_ground_state_density
    if ground_state_dir:
        plan["meta"]["ground_state_dir"] = ground_state_dir
    
    # 1. 应用 effects 并清理
    aggregated_effect = apply_effects(valuelist)
    sanitized_effect = sanitize_effect(aggregated_effect)
    
    # 1.1 汇总 physics.requires
    physics = sanitized_effect.get("physics", {})
    requires = physics.get("requires", {})
    needs_ground_state = requires.get("ground_state_density", False)
    needs_realspace_charge = requires.get("realspace_charge_cube", False)
    needs_k_line_path = requires.get("k_line_path", False)
    
    # 1.2 检查 need_charge_cube（从 properties 判断）
    properties = valuelist.get("properties", [])
    need_charge_cube = (
        "导出结果文件（电荷密度/波函数等）" in properties or
        "看静电势/电势分布" in properties
    )
    
    # 2. 从 effects 提取 keys（keys-only 版本）
    input_req_keys = sanitized_effect["input"]["required_keys"]
    input_rec_keys = sanitized_effect["input"]["recommended_keys"]
    input_cond_keys = []
    # 收集 conditional_keys 中满足条件的 add_keys
    for cond in sanitized_effect["input"].get("conditional_keys", []):
        when = cond.get("when", {})
        if _evaluate_condition(when, valuelist):
            input_cond_keys.extend(cond.get("add_keys", []))
    
    # 2.1 合并所有 input keys（去重并排序）
    all_input_keys = sorted(list(set(input_req_keys + input_rec_keys + input_cond_keys)))
    
    # 2.2 检查 SOC 冲突（从 valuelist 直接检查）
    if "lspinorb" in all_input_keys:
        task = valuelist.get("task")
        if task in ["结构优化（relax）", "晶胞优化（cell-relax）", "分子动力学（MD）"]:
            plan["conflicts"].append({
                "type": "SOC_with_force_task",
                "message": "SOC 下无法计算力/应力，无法进行结构优化或 MD。建议改为单点计算（SCF）。"
            })
    
    # 2.3 structure_source
    structure_source = valuelist.get("structure_source")
    stru_req_keys = sanitized_effect["stru"]["required_keys"]
    if "need_file" in stru_req_keys:
        plan["derived"]["need_structure_file"] = True
    else:
        plan["derived"]["need_structure_file"] = False
        if structure_source != "从文件导入结构":
            plan["warnings"].append("需要用户提供结构信息或替换 STRU 文件")
    
    # 2.9 根据 physics.requires 推导 pipeline steps（物理前置条件驱动，keys-only 版本）
    pipeline_steps = []
    
    # 2.9.1 检查是否需要 band_nscf 步骤（永远生成，如果选择了算能带）
    if "算能带" in valuelist.get("properties", []):
        # 获取算能带的 effect
        band_effect = get_effect("properties", "算能带")
        band_input_keys = band_effect["input"]["recommended_keys"]  # 只取 keys，不取 value
        band_kpt_spec = band_effect["kpt"].get("spec", {})
        
        # 去重并排序
        band_input_keys = sorted(list(set(band_input_keys)))
        
        step_band = {
            "id": "band_nscf",
            "input_keys": band_input_keys,  # 只输出 keys，不输出具体值
            "kpt_spec": band_kpt_spec
        }
        pipeline_steps.append(step_band)
    
    # 2.9.2 检查是否需要 prepare_ground_state 步骤
    if needs_ground_state and not has_ground_state_density:
        # 需要生成 SCF 步骤来准备基态密度
        scf_keys = ["calculation"]  # 只列 keys
        # 如果 need_charge_cube==true 且存在 prepare_ground_state，添加 out_chg key
        if need_charge_cube:
            scf_keys.append("out_chg")
        
        # 去重并排序
        scf_keys = sorted(list(set(scf_keys)))
        
        step_scf = {
            "id": "prepare_ground_state",
            "input_keys": scf_keys,  # 只输出 keys，不输出具体值
            "kpt_spec": {
                "filename": "KPT",
                "mode": "Mesh"
            }
        }
        # 插入到 steps 前面
        pipeline_steps.insert(0, step_scf)
    elif needs_ground_state and has_ground_state_density:
        # 复用已有基态密度，不生成 SCF
        plan["warnings"].append(
            "复用基态密度：请确保复用目录存在可用的密度/重启文件，否则 init_chg=file 的 nscf 可能失败"
        )
        # 如果 need_charge_cube==true 且不存在 prepare_ground_state，添加警告
        if need_charge_cube:
            plan["warnings"].append(
                "本次未执行 SCF，无法新生成电荷密度/电势 cube；请确认复用目录是否已有产物"
            )
    
    # 2.9.3 如果没有其他步骤，默认生成一个 SCF 步骤
    if not pipeline_steps:
        # 普通 SCF 计算
        scf_keys = ["calculation"]
        # 如果 need_charge_cube==true，添加 out_chg key
        if need_charge_cube:
            scf_keys.append("out_chg")
        
        # 去重并排序
        scf_keys = sorted(list(set(scf_keys)))
        
        step_scf = {
            "id": "prepare_ground_state",
            "input_keys": scf_keys,  # 只输出 keys，不输出具体值
            "kpt_spec": {
                "filename": "KPT",
                "mode": "Mesh"
            }
        }
        pipeline_steps.append(step_scf)
    
    plan["pipeline"]["steps"] = pipeline_steps
    
    # 3. 检查冲突：Gamma-only 与 k_line_path（同时生成 note_item）
    k_scheme = valuelist.get("k_scheme")
    if k_scheme == "k点：只算Γ点（Gamma-only）" and needs_k_line_path:
        plan["conflicts"].append({
            "type": "Gamma_only_with_band",
            "message": "Gamma-only 无法生成 KLINES 能带路径（需要线性k路径）"
        })
        # 这个冲突的 note_item 会在 _merge_note_items 中通过 validate 生成
    
    # 4. 合并 warnings 和 conflicts
    plan["warnings"].extend(sanitized_effect.get("warnings", []))
    plan["conflicts"].extend(sanitized_effect.get("conflicts", []))
    
    # 5. 合并 note_items（耦合解释）
    note_items = _merge_note_items(sanitized_effect, valuelist)
    plan["notes"] = note_items
    
    # 5.1 生成人类可读的 note_text（可选）
    plan["note_text"] = _render_note_text(note_items)
    
    return plan

def _merge_note_items(sanitized_effect: Dict[str, Any], valuelist: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    合并所有 note_items，去重并排序
    
    Args:
        sanitized_effect: 清理后的 effect
        valuelist: 值列表
    
    Returns:
        合并后的 note_items 列表（已排序）
    """
    all_note_items = []
    
    # 1. 从 sanitized_effect 收集 note_items
    if "note_items" in sanitized_effect:
        all_note_items.extend(sanitized_effect["note_items"])
    
    # 2. 从 validate 生成额外的耦合 note_items
    validate_notes = generate_coupling_notes(valuelist)
    all_note_items.extend(validate_notes)
    
    # 3. 去重：按 id
    seen_ids = set()
    unique_items = []
    for item in all_note_items:
        item_id = item.get("id")
        if item_id and item_id not in seen_ids:
            seen_ids.add(item_id)
            unique_items.append(item)
        elif not item_id:
            # 没有 id 的也保留（但可能重复）
            unique_items.append(item)
    
    # 4. 排序：conflict > coupling > requires > tip
    type_order = {"conflict": 0, "coupling": 1, "requires": 2, "tip": 3}
    unique_items.sort(key=lambda x: type_order.get(x.get("type", "tip"), 99))
    
    return unique_items


def _render_note_text(note_items: List[Dict[str, Any]]) -> str:
    """
    将 note_items 渲染为人类可读的文本（可选）
    
    Args:
        note_items: note_items 列表
    
    Returns:
        渲染后的文本
    """
    if not note_items:
        return ""
    
    lines = []
    for item in note_items:
        item_type = item.get("type", "tip")
        message = item.get("message", "")
        because = item.get("because", [])
        adds_keys = item.get("adds_keys", [])
        
        # 根据类型添加前缀
        if item_type == "conflict":
            prefix = "[冲突] "
        elif item_type == "coupling":
            prefix = "[耦合] "
        elif item_type == "requires":
            prefix = "[需要] "
        else:
            prefix = "[提示] "
        
        line = f"{prefix}{message}"
        if because:
            line += f"（原因：{', '.join(because)}）"
        if adds_keys:
            line += f" [涉及参数：{', '.join(adds_keys)}]"
        
        lines.append(line)
    
    return "\n".join(lines)

