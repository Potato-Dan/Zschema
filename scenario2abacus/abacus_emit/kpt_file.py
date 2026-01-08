"""生成 KPT/KLINES 文件：支持 mesh 和 klines 两种模式"""

from typing import Dict, Any, Tuple

def generate_kpt(
    plan: Dict[str, Any],
    valuelist: Dict[str, Any],
    kind: str,
    kpt_filename: str
) -> Tuple[str, bool]:
    """
    生成 KPT 或 KLINES 文件
    
    Args:
        plan: 执行计划
        valuelist: 值列表
        kind: "mesh" 或 "klines"
        kpt_filename: "KPT" 或 "KLINES"
    
    Returns:
        (KPT/KLINES 内容, is_optional)
    """
    derived = plan.get("derived", {})
    defaults = plan.get("defaults", {})
    
    if kind == "mesh":
        # 生成网格 KPT
        is_optional = derived.get("kpt_optional", False)
        
        # Gamma-only
        if derived.get("gamma_only"):
            kpt_content = "K_POINTS\n0\nGamma\n1 1 1 0 0 0\n"
            return kpt_content, False
        
        # 如果使用 kspacing，生成最小 KPT（可选）
        if derived.get("use_kspacing"):
            kmesh = defaults.get("kmesh_fallback", [4, 4, 4])
            kpt_content = f"K_POINTS\n0\nGamma\n{kmesh[0]} {kmesh[1]} {kmesh[2]} 0 0 0\n"
            return kpt_content, True
        
        # 用户提供 KPT 文件或默认
        kmesh = defaults.get("kmesh_fallback", [4, 4, 4])
        kpt_content = f"K_POINTS\n0\nGamma\n{kmesh[0]} {kmesh[1]} {kmesh[2]} 0 0 0\n"
        return kpt_content, False
    
    elif kind == "klines":
        # 生成 klines（最小可用的 Line 模式占位）
        # 这是一个占位符，用户需要替换为真实的高对称路径
        klines_content = """K_POINTS
1
Line
0.0 0.0 0.0  0.5 0.5 0.5  20
"""
        # 在 plan 中添加警告（由调用者处理）
        return klines_content, False
    
    else:
        raise ValueError(f"Unknown kpt kind: {kind}")

