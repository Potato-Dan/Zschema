"""INPUT 文件渲染：从参数字典生成文本"""

from typing import Dict, Any

# 参数渲染顺序（优先级）
PARAM_ORDER = [
    "calculation",
    "gamma_only",
    "kspacing",
    "kpoint_file",
    "nspin",
    "lspinorb",
    "basis_type",
    "orbital_dir",
    "ecutwfc",
    "ecutrho",
    "scf_thr",
    "scf_nmax",
    "force_thr",
    "stress_thr",
    "relax_nmax",
    "md_type",
    "md_tfirst",
    "md_tlast",
    "md_dt",
    "md_nstep",
    "vdw_method",
    "out_chg",
    "init_chg",
    "out_band",
    "stru_file",
    "pseudo_dir",
]

def render_input(params: Dict[str, Any]) -> str:
    """
    将参数字典渲染为 ABACUS INPUT 文件文本
    
    Args:
        params: ABACUS INPUT 参数字典
    
    Returns:
        INPUT 文件内容字符串（包含 INPUT_PARAMETERS 头）
    """
    lines = ["INPUT_PARAMETERS"]
    
    # 按顺序渲染参数
    rendered_params = set()
    for key in PARAM_ORDER:
        if key in params:
            value = params[key]
            lines.append(_format_param(key, value))
            rendered_params.add(key)
    
    # 渲染其他未在顺序中的参数
    for key, value in sorted(params.items()):
        if key not in rendered_params:
            lines.append(_format_param(key, value))
    
    return "\n".join(lines) + "\n"

def _format_param(key: str, value: Any) -> str:
    """格式化单个参数行"""
    # 字符串值
    if isinstance(value, str):
        return f"{key:<20} {value}"
    # 数值（int/float）
    elif isinstance(value, (int, float)):
        return f"{key:<20} {value}"
    # 布尔值转为 0/1
    elif isinstance(value, bool):
        return f"{key:<20} {1 if value else 0}"
    # 其他类型转为字符串
    else:
        return f"{key:<20} {str(value)}"

