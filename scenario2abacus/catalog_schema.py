"""Catalog 中允许的 input_settings key 白名单"""

# ABACUS INPUT 参数键白名单（覆盖现有代码中使用的键）
ALLOWED_INPUT_SETTINGS_KEYS = {
    # 计算类型
    "calculation",
    "scf_thr",
    "scf_nmax",
    "relax_method",
    "relax_nmax",
    "force_thr_ev",
    "stress_thr",
    "fixed_ibrav",
    
    # k 点相关
    "kspacing",
    "kpoint_file",
    "gamma_only",
    
    # 对称性
    "symmetry",
    "dip_cor_flag",
    "efield_flag",
    
    # 范德华
    "vdw_method",
    
    # 自旋相关
    "nspin",
    "lspinorb",
    "noncolin",
    
    # 设备/求解器
    "device",
    "ks_solver",
    
    # 输出相关（out_* 前缀）
    "out_chg",
    "out_band",
    "out_dos",
    "out_pot",
    "out_wfc",
    "out_dm",
    
    # 其他
    "init_chg",
    "basis_type",
    "ecutwfc",
    "ecutrho",
    "pseudo_dir",
    "orbital_dir",
    "stru_file",
}

def is_allowed_key(key: str) -> bool:
    """检查 key 是否在白名单中（支持 out_* 前缀）"""
    if key in ALLOWED_INPUT_SETTINGS_KEYS:
        return True
    if key.startswith("out_"):
        return True
    return False

