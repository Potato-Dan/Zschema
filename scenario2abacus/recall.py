"""候选召回：基于关键词/同义词将每个 slot 候选缩到 topK=6~8"""

from typing import Dict, List
from .schema import SCHEMA, get_slot_values

# 关键词映射：自然语言关键词 -> slot value
KEYWORD_MAP = {
    "system_form": {
        "块体晶体/固体（周期）": ["块体", "晶体", "固体", "周期", "bulk", "crystal", "solid", "periodic", "体相"],
        "表面/薄膜（slab）": ["表面", "薄膜", "slab", "surface", "film", "二维", "2D"],
        "纳米线/链（1D）": ["纳米线", "链", "1D", "nanowire", "chain", "一维", "线"],
        "分子/团簇（非周期）": ["分子", "团簇", "cluster", "molecule", "非周期", "非周期性", "孤立"],
        "不确定体系类型（你帮我判断）": []
    },
    "structure_source": {
        "从文件导入结构": ["文件", "导入", "file", "import", ".cif", ".vasp", "POSCAR", ".xyz", ".stru"],
        "我直接给晶格参数+原子坐标": ["晶格", "坐标", "lattice", "coordinate", "直接", "手动"],
        "我只有材料名/化学式": ["材料名", "化学式", "formula", "material", "只有"],
        "从材料数据库找一个结构": ["数据库", "database", "查找", "找"]
    },
    "task": {
        "单点/自洽（SCF）": ["单点", "自洽", "SCF", "scf", "能量", "energy"],
        "结构优化（relax）": ["结构优化", "relax", "优化", "optimize", "原子位置"],
        "晶胞优化（cell-relax）": ["晶胞优化", "cell-relax", "cell relax", "晶胞", "体积"],
        "分子动力学（MD）": ["分子动力学", "MD", "md", "动力学", "dynamics"],
        "不确定任务（你推荐）": []
    },
    "k_scheme": {
        "k点：自动（按密度/间距）": ["自动", "auto", "密度", "间距", "kspacing", "k mesh"],
        "k点：我有K点文件（KPT）": ["KPT", "kpt", "K点文件", "k点文件", "k file"],
        "k点：只算Γ点（Gamma-only）": ["Gamma", "gamma", "Γ点", "只算", "单点", "gamma only"]
    },
    "method_options": {
        "考虑磁性（自旋极化）": ["磁性", "自旋", "spin", "magnetic", "magnetism", "磁"],
        "考虑自旋轨道耦合（SOC）": ["自旋轨道", "SOC", "soc", "spin-orbit", "spin orbit"],
        "加U（DFT+U）": ["U", "DFT+U", "dft+u", "Hubbard", "hubbard"],
        "考虑范德华/弱相互作用（vdW）": ["范德华", "vdW", "vdw", "van der Waals", "弱相互作用"],
        "用混合泛函（Hybrid）": ["混合泛函", "hybrid", "HSE", "PBE0"],
        "加外电场/门控（E-field/Gate）": ["电场", "门控", "E-field", "gate", "gate voltage"],
        "溶剂环境（隐式溶剂）": ["溶剂", "solvent", "隐式", "implicit"],
        "指定占据/激发态（固定占据）": ["占据", "激发态", "occupation", "excited"]
    },
    "properties": {
        "算能带": ["能带", "band", "band structure", "能带结构"],
        "算态密度（DOS/PDOS）": ["态密度", "DOS", "dos", "PDOS", "pdos", "密度"],
        "做电荷分析": ["电荷", "charge", "Bader", "bader", "分析"],
        "算极化": ["极化", "polarization", "polar"],
        "看静电势/电势分布": ["静电势", "电势", "electrostatic", "potential"],
        "导出结果文件（电荷密度/波函数等）": ["导出", "export", "电荷密度", "波函数", "wavefunction"]
    },
    "run_accel": {
        "GPU加速": ["GPU", "gpu", "加速", "accelerate"],
        "大体系加速求解（PEXSI）": ["PEXSI", "pexsi", "大体系", "large system"]
    }
}

def recall_candidates(text: str, slot: str, top_k: int = 8) -> List[str]:
    """
    召回候选值：基于关键词匹配，返回 top_k 个最相关的候选
    
    Args:
        text: 输入的自然语言文本
        slot: slot 名称
        top_k: 返回的候选数量（默认8）
    
    Returns:
        候选值列表，按相关性排序
    """
    text_lower = text.lower()
    all_values = get_slot_values(slot)
    keywords = KEYWORD_MAP.get(slot, {})
    
    # 计算每个 value 的匹配分数
    scores = []
    for value in all_values:
        score = 0
        value_keywords = keywords.get(value, [])
        for keyword in value_keywords:
            if keyword.lower() in text_lower or keyword in text:
                score += 1
        scores.append((score, value))
    
    # 按分数排序，取 top_k
    scores.sort(reverse=True, key=lambda x: x[0])
    candidates = [value for score, value in scores[:top_k] if score > 0]
    
    # 如果候选不足 top_k，补充默认值（按顺序）
    if len(candidates) < top_k:
        for value in all_values:
            if value not in candidates:
                candidates.append(value)
                if len(candidates) >= top_k:
                    break
    
    # 如果仍然不足，至少返回所有值
    if not candidates:
        candidates = all_values[:top_k]
    
    return candidates[:top_k]

def recall_all_candidates(text: str, top_k: int = 8) -> Dict[str, List[str]]:
    """
    为所有 slot 召回候选
    
    Returns:
        {slot: [候选值列表]}
    """
    from .schema import get_all_slots
    
    result = {}
    for slot in get_all_slots():
        result[slot] = recall_candidates(text, slot, top_k)
    return result

