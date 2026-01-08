"""生成 STRU：优先支持"用户提供结构文件路径"或"用户粘贴坐标"；否则生成 stub"""

import os
from typing import Dict, Any, Optional

def generate_stru(plan: Dict[str, Any], valuelist: Dict[str, Any], 
                  structure_file: Optional[str] = None) -> tuple[str, Dict[str, Any]]:
    """
    生成 STRU 文件
    
    Args:
        plan: 执行计划
        valuelist: 值列表
        structure_file: 用户提供的结构文件路径（可选）
    
    Returns:
        (STRU 内容, 元数据字典)
    """
    metadata = {}
    
    # 如果用户提供了结构文件
    if structure_file and os.path.exists(structure_file):
        file_ext = os.path.splitext(structure_file)[1].lower()
        
        if file_ext == ".stru":
            # 直接复制
            with open(structure_file, 'r', encoding='utf-8') as f:
                stru_content = f.read()
            metadata["source"] = "copied_from_file"
            metadata["source_file"] = structure_file
            return stru_content, metadata
        else:
            # 其他格式暂不支持转换，生成 stub 并提示
            metadata["source"] = "stub_unsupported_format"
            metadata["source_file"] = structure_file
            metadata["warning"] = f"不支持 {file_ext} 格式转换，请手动转换或提供 STRU 文件"
    
    # 生成 stub STRU
    stru_content = """ATOMIC_SPECIES
H  1.008  H.upf
# 请替换为实际原子类型和赝势文件

LATTICE_CONSTANT
1.8897259886
# 晶格常数（Bohr）

LATTICE_VECTORS
1.0  0.0  0.0
0.0  1.0  0.0
0.0  0.0  1.0
# 请替换为实际晶格矢量

ATOMIC_POSITIONS
Direct
H  0.0  0.0  0.0  0  0  0
# 请替换为实际原子坐标

"""
    metadata["source"] = "stub"
    metadata["warning"] = "这是模板文件，需要用户替换为真实结构"
    
    return stru_content, metadata

