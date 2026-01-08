"""验证 note_items 是否已正确添加"""

from scenario2abacus.mapping_kb import MAPPING_KB

def check_note_items(slot, value, expected_ids):
    """检查指定条目的 note_items"""
    entry = MAPPING_KB[slot][value]
    note_items = entry.get("note_items", [])
    actual_ids = [item.get("id") for item in note_items]
    
    print(f"\n{slot}::{value}")
    print(f"  note_items 数量: {len(note_items)}")
    print(f"  IDs: {actual_ids}")
    
    # 检查是否有重复的 id
    if len(actual_ids) != len(set(actual_ids)):
        print(f"  [WARNING] 发现重复的 id!")
        from collections import Counter
        duplicates = [id for id, count in Counter(actual_ids).items() if count > 1]
        print(f"  重复的 id: {duplicates}")
    else:
        print(f"  [OK] 没有重复的 id")
    
    # 检查是否包含期望的 id
    missing = set(expected_ids) - set(actual_ids)
    if missing:
        print(f"  [WARNING] 缺少期望的 id: {missing}")
    else:
        print(f"  [OK] 包含所有期望的 id")

# 测试 A) task 组
print("=" * 60)
print("A) task 组")
print("=" * 60)
check_note_items("task", "单点/自洽（SCF）", ["task_scf_core_keys"])
check_note_items("task", "结构优化（relax）", ["task_relax_force_stop"])
check_note_items("task", "晶胞优化（cell-relax）", ["task_cell_relax_force_stress_stop"])
check_note_items("task", "分子动力学（MD）", ["task_md_trajectory_control"])

# 测试 B) properties 组
print("\n" + "=" * 60)
print("B) properties 组")
print("=" * 60)
check_note_items("properties", "算能带", [
    "band_requires_ground_state_density",
    "band_requires_k_line_path",
    "band_coupling_keys",
    "band_requires_gs_density",
    "band_requires_kline_and_klines_file",
    "band_input_keys_bundle"
])
check_note_items("properties", "算态密度（DOS/PDOS）", [
    "dos_requires_ground_state",
    "dos_coupling_keys",
    "dos_typically_needs_dense_kmesh",
    "dos_often_requires_gs_density"
])
check_note_items("properties", "看静电势/电势分布", ["realspace_cube_depends_on_output_keys"])
check_note_items("properties", "导出结果文件（电荷密度/波函数等）", ["realspace_cube_depends_on_output_keys"])

# 测试 C) k_scheme 组
print("\n" + "=" * 60)
print("C) k_scheme 组")
print("=" * 60)
check_note_items("k_scheme", "k点：只算Γ点（Gamma-only）", [
    "gamma_only_info",
    "k_gamma_only_couples_input_and_sampling"
])
check_note_items("k_scheme", "k点：自动（按密度/间距）", ["kspacing_controls_kmesh_density"])
check_note_items("k_scheme", "k点：我有K点文件（KPT）", ["kpt_file_overrides_auto_kmesh"])

# 测试 D) system_form 组
print("\n" + "=" * 60)
print("D) system_form 组")
print("=" * 60)
check_note_items("system_form", "表面/薄膜（slab）", [
    "slab_coupling_common",
    "slab_symmetry_dipole_vdw_bundle"
])
check_note_items("system_form", "分子/团簇（非周期）", [
    "molecule_coupling",
    "molecule_gamma_symmetry_bundle"
])

# 测试 E) method_options 组
print("\n" + "=" * 60)
print("E) method_options 组")
print("=" * 60)
check_note_items("method_options", "考虑磁性（自旋极化）", ["spin_polarized_requires_nspin"])
check_note_items("method_options", "考虑自旋轨道耦合（SOC）", [
    "validate_soc_conflict_with_force",
    "soc_key_enables_relativistic"
])
check_note_items("method_options", "加U（DFT+U）", ["dftu_requires_u_value"])
check_note_items("method_options", "考虑范德华/弱相互作用（vdW）", ["vdw_method_affects_binding"])

print("\n" + "=" * 60)
print("验证完成！")
print("=" * 60)

