"""集中映射模块：valuelist → ABACUS 参数"""

from dataclasses import dataclass
from typing import Dict, Any, List, Optional

@dataclass
class StepSpec:
    """步骤规格"""
    step_id: str  # 如 "01_scf", "02_band"
    calculation: str  # "scf", "nscf"
    kpt_kind: str  # "mesh" 或 "klines"
    kpt_filename: str  # "KPT" 或 "KLINES"
    input_patch: Dict[str, Any]  # 额外的参数补丁

def job_class_from_valuelist(valuelist: Dict[str, Any]) -> str:
    """
    从 valuelist 判定 job_class
    
    Returns:
        "band" 或 "scf"
    """
    properties = valuelist.get("properties", [])
    if "算能带" in properties:
        return "band"
    return "scf"

def build_steps(valuelist: Dict[str, Any], plan: Optional[Dict[str, Any]] = None) -> List[StepSpec]:
    """
    根据 plan["pipeline"]["steps"] 构建步骤列表（物理前置条件驱动）
    
    Args:
        valuelist: 值列表
        plan: 执行计划（必须，包含 pipeline.steps）
    
    Returns:
        StepSpec 列表
    """
    if plan is None:
        # 回退到旧逻辑（兼容性）
        job_class = job_class_from_valuelist(valuelist)
        if job_class == "band":
            steps = [
                StepSpec(
                    step_id="prepare_ground_state",
                    calculation="scf",
                    kpt_kind="mesh",
                    kpt_filename="KPT",
                    input_patch={}
                ),
                StepSpec(
                    step_id="band_nscf",
                    calculation="nscf",
                    kpt_kind="klines",
                    kpt_filename="KLINES",
                    input_patch={
                        "init_chg": "file",
                        "out_band": 1,
                        "kpoint_file": "KLINES"
                    }
                )
            ]
        else:
            steps = [
                StepSpec(
                    step_id="prepare_ground_state",
                    calculation="scf",
                    kpt_kind="mesh",
                    kpt_filename="KPT",
                    input_patch={}
                )
            ]
        return steps
    
    # 从 plan["pipeline"]["steps"] 构建 StepSpec
    pipeline_steps = plan.get("pipeline", {}).get("steps", [])
    steps = []
    
    for step_def in pipeline_steps:
        step_id = step_def["id"]
        input_patch = step_def.get("input_patch", {})
        kpt_spec = step_def.get("kpt_spec", {})
        
        # 从 input_patch 提取 calculation
        calculation = input_patch.get("calculation", "scf")
        
        # 从 kpt_spec 提取 kpt 信息
        kpt_filename = kpt_spec.get("filename", "KPT")
        kpt_mode = kpt_spec.get("mode", "Mesh")
        kpt_kind = "klines" if kpt_mode == "Line" else "mesh"
        
        steps.append(StepSpec(
            step_id=step_id,
            calculation=calculation,
            kpt_kind=kpt_kind,
            kpt_filename=kpt_filename,
            input_patch=input_patch
        ))
    
    return steps

def build_input_params(
    plan: Dict[str, Any],
    valuelist: Dict[str, Any],
    step: StepSpec
) -> Dict[str, Any]:
    """
    从 plan、valuelist 和 step 构建 ABACUS INPUT 参数字典
    
    这是唯一的 value→ABACUS INPUT 参数映射入口
    
    Args:
        plan: 执行计划
        valuelist: 值列表
        step: 步骤规格
    
    Returns:
        ABACUS INPUT 参数字典
    """
    params = {}
    
    # 1. calculation（由 step 决定）
    params["calculation"] = step.calculation
    
    # 2. k 点方案（互斥规则）
    derived = plan.get("derived", {})
    
    # 优先检查 gamma_only（最高优先级）
    if derived.get("gamma_only"):
        params["gamma_only"] = 1
        # 不允许同时输出 kpoint_file / kspacing
        # 但如果是 klines step，仍然需要 kpoint_file（gamma_only 会覆盖）
        # 实际上 gamma_only 时不应该有 klines，但为了安全，这里不设置 kpoint_file
    elif step.kpt_kind == "klines":
        # band 的 step2 必须写 kpoint_file=KLINES（除非 gamma_only）
        params["kpoint_file"] = step.kpt_filename
    elif derived.get("use_kspacing"):
        # kspacing 模式（不设置 kpoint_file）
        params["kspacing"] = plan.get("defaults", {}).get("kspacing", 0.20)
    else:
        # 默认：使用 kpoint_file（mesh 模式）
        params["kpoint_file"] = step.kpt_filename
    
    # 3. 自旋设置
    params["nspin"] = derived.get("nspin", 1)
    
    # 4. SOC 设置
    if derived.get("lspinorb"):
        params["lspinorb"] = 1
    
    # 5. 基组（默认 pw，支持 lcao）
    basis_type = derived.get("basis_type", "pw")
    params["basis_type"] = basis_type
    if basis_type == "lcao":
        params["orbital_dir"] = plan.get("defaults", {}).get("orbital_dir", "./")
    
    # 6. 保守默认值
    defaults = plan.get("defaults", {})
    params["ecutwfc"] = defaults.get("ecutwfc", 50)
    params["ecutrho"] = defaults.get("ecutrho", 200)
    params["scf_thr"] = defaults.get("scf_thr", 1e-6)
    params["scf_nmax"] = defaults.get("scf_nmax", 100)
    
    # 7. 结构文件
    params["stru_file"] = "STRU"
    
    # 8. 赝势目录
    params["pseudo_dir"] = defaults.get("pseudo_dir", "./")
    
    # 9. 如果 relax，添加相关参数
    if step.calculation in ["relax", "cell-relax"]:
        params["force_thr"] = defaults.get("force_thr", 0.01)
        params["stress_thr"] = defaults.get("stress_thr", 0.1)
        params["relax_nmax"] = defaults.get("relax_nmax", 50)
    
    # 10. MD 相关
    if step.calculation == "md":
        params["md_type"] = defaults.get("md_type", 1)
        params["md_tfirst"] = defaults.get("md_tfirst", 300)
        params["md_tlast"] = defaults.get("md_tlast", 300)
        params["md_dt"] = defaults.get("md_dt", 1.0)
        params["md_nstep"] = defaults.get("md_nstep", 1000)
    
    # 11. vdW
    if derived.get("vdw_method"):
        params["vdw_method"] = defaults.get("vdw_method", "d2")
    
    # 12. DFT+U（需要用户指定具体值，这里只标记）
    if derived.get("dft_plus_u"):
        # 不在这里设置，需要用户后续配置
        pass
    
    # 13. 应用 step 的 input_patch（覆盖前面的设置）
    params.update(step.input_patch)
    
    return params

