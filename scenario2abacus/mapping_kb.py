"""映射知识库：单个 value -> effects（影响 INPUT/KPT/STRU/PIPELINE）"""

from typing import Dict, Any, List, Optional
from copy import deepcopy

# Effects 数据结构定义（keys-only 版本）
# effect = {
#   "input": {
#     "required_keys": [...],      # 必须的 ABACUS INPUT key 列表（只列 key，不写 value）
#     "recommended_keys": [...],   # 推荐的 ABACUS INPUT key 列表
#     "conditional_keys": [        # 条件性的 key 列表
#       {"when": "<condition>", "add_keys": [...]}
#     ]
#   },
#   "kpt": {
#     "required_keys": [...],
#     "recommended_keys": [...],
#     "spec": {"filename": "...", "mode": "..."}  # 内部元信息，不是 ABACUS 参数
#   },
#   "stru": {
#     "required_keys": [...],
#     "recommended_keys": [...]
#   },
#   "physics": {
#     "requires": {
#       "ground_state_density": true/false,
#       "k_line_path": true/false,
#       "realspace_charge_cube": true/false
#     },
#     "produces": {
#       "band_eigenvalues": true/false
#     }
#   },
#   "note": "..."  # 可选说明
# }

# 映射知识库
MAPPING_KB = {
    "task": {
        "单点/自洽（SCF）": {
            "input": {
                "required_keys": ["calculation"],
                "recommended_keys": ["scf_thr", "scf_nmax"],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "单点计算，不涉及结构优化",
            "note_items": [
                {
                    "id": "task_scf_core_keys",
                    "type": "coupling",
                    "message": "SCF 的收敛与稳定性主要由收敛阈值与最大迭代控制",
                    "because": ["SCF 需要迭代到电荷密度收敛，阈值与迭代上限直接决定是否收敛与耗时"],
                    "adds_keys": ["calculation", "scf_thr", "scf_nmax"]
                }
            ]
        },
        "结构优化（relax）": {
            "input": {
                "required_keys": ["calculation", "relax_method"],
                "recommended_keys": ["force_thr", "relax_nmax"],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "结构优化，原子位置可变",
            "note_items": [
                {
                    "id": "task_relax_force_stop",
                    "type": "coupling",
                    "message": "relax 的停止条件通常由力阈值与最大步数决定",
                    "because": ["结构优化迭代直到力满足阈值或达到最大步数"],
                    "adds_keys": ["calculation", "relax_method", "force_thr", "relax_nmax"]
                }
            ]
        },
        "晶胞优化（cell-relax）": {
            "input": {
                "required_keys": ["calculation", "relax_method"],
                "recommended_keys": ["force_thr", "stress_thr", "relax_nmax"],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "晶胞优化，体积和形状可变",
            "note_items": [
                {
                    "id": "task_cell_relax_force_stress_stop",
                    "type": "coupling",
                    "message": "cell-relax 同时受力阈值与应力阈值约束",
                    "because": ["晶胞参数会随应力更新，通常需要同时满足力与应力收敛标准"],
                    "adds_keys": ["calculation", "relax_method", "force_thr", "stress_thr", "relax_nmax"]
                }
            ]
        },
        "分子动力学（MD）": {
            "input": {
                "required_keys": ["calculation"],
                "recommended_keys": ["md_type", "md_tfirst", "md_tlast", "md_dt", "md_nstep"],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "分子动力学模拟",
            "note_items": [
                {
                    "id": "task_md_trajectory_control",
                    "type": "coupling",
                    "message": "MD 的轨迹质量与总模拟时间由时间步长、步数与温度设定共同决定",
                    "because": ["时间步长×步数=总时长；初末温度与温控方式决定热化过程与系综"],
                    "adds_keys": ["calculation", "md_type", "md_dt", "md_nstep", "md_tfirst", "md_tlast"]
                }
            ]
        },
        "不确定任务（你推荐）": {
            "input": {
                "required_keys": ["calculation"],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "默认单点计算"
        }
    },
    "properties": {
        "算能带": {
            "input": {
                "required_keys": [],
                "recommended_keys": ["calculation", "init_chg", "out_band", "kpoint_file"],
                "conditional_keys": []
            },
            "kpt": {
                "required_keys": [],
                "recommended_keys": [],
                "spec": {
                    "filename": "KLINES",
                    "mode": "Line"
                }
            },
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {
                    "ground_state_density": True,
                    "k_line_path": True
                },
                "produces": {
                    "band_eigenvalues": True
                }
            },
            "note_items": [
                {
                    "id": "band_requires_ground_state_density",
                    "type": "requires",
                    "message": "能带计算需要基态密度作为输入",
                    "because": ["NSCF band 计算依赖已收敛的基态电荷密度"],
                    "needs": ["ground_state_density"]
                },
                {
                    "id": "band_requires_k_line_path",
                    "type": "requires",
                    "message": "能带计算需要高对称 k 路径",
                    "because": ["能带结构沿高对称路径计算"],
                    "needs": ["k_line_path"]
                },
                {
                    "id": "band_coupling_keys",
                    "type": "coupling",
                    "message": "能带计算会涉及多个 INPUT 参数",
                    "because": ["NSCF band 需要从基态读取电荷密度，并输出能带结果"],
                    "adds_keys": ["kpoint_file", "out_band", "init_chg", "calculation"]
                },
                {
                    "id": "band_requires_gs_density",
                    "type": "requires",
                    "message": "能带计算（NSCF band）通常需要已收敛的基态电荷密度作为初始化",
                    "because": ["NSCF band 常从基态密度/波函数初始化以保证结果稳定"],
                    "needs": ["ground_state_density"]
                },
                {
                    "id": "band_requires_kline_and_klines_file",
                    "type": "requires",
                    "message": "能带计算需要高对称 k 路径，并通常使用 KLINES（Line 模式）",
                    "because": ["能带结构沿高对称路径输出；KPT 文件与 mode 决定采样方式"],
                    "needs": ["k_line_path"],
                    "adds_keys": ["kpoint_file"]
                },
                {
                    "id": "band_input_keys_bundle",
                    "type": "coupling",
                    "message": "能带输出与初始化由 out_band、init_chg、kpoint_file 等 INPUT key 共同决定",
                    "because": ["需要指定如何初始化电荷/波函数，以及是否输出能带本征值/信息"],
                    "adds_keys": ["calculation", "init_chg", "out_band", "kpoint_file"]
                }
            ]
        },
        "算态密度（DOS/PDOS）": {
            "input": {"required_keys": [], "recommended_keys": ["out_dos"], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note_items": [
                {
                    "id": "dos_requires_ground_state",
                    "type": "requires",
                    "message": "DOS 计算通常需要已收敛的基态",
                    "because": ["DOS 计算需要已收敛的基态"],
                    "needs": ["ground_state_density"]
                },
                {
                    "id": "dos_coupling_keys",
                    "type": "coupling",
                    "message": "DOS 通常在 NSCF/静态计算阶段输出",
                    "because": ["DOS 计算通常在 NSCF 阶段进行"],
                    "adds_keys": ["out_dos", "kpoint_file", "init_chg", "calculation"]
                },
                {
                    "id": "dos_typically_needs_dense_kmesh",
                    "type": "tip",
                    "message": "DOS/PDOS 通常需要更密的 k 网格以获得平滑谱线",
                    "because": ["DOS 对 k 点采样敏感，k 网格越密谱线越平滑（但更耗时）"]
                },
                {
                    "id": "dos_often_requires_gs_density",
                    "type": "requires",
                    "message": "DOS/PDOS 通常基于已收敛的基态结果进行输出（常见做法：SCF 后接 NSCF）",
                    "because": ["需要稳定的电子结构作为谱线计算基础"],
                    "needs": ["ground_state_density"],
                    "adds_keys": ["out_dos", "init_chg", "kpoint_file", "calculation"]
                }
            ]
        },
        "做电荷分析": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "暂未实现，留空"
        },
        "算极化": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "暂未实现，留空"
        },
        "看静电势/电势分布": {
            "input": {"required_keys": [], "recommended_keys": ["out_chg"], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {
                    "realspace_charge_cube": True
                },
                "produces": {}
            },
            "note": "需要电荷密度cube文件",
            "note_items": [
                {
                    "id": "realspace_cube_depends_on_output_keys",
                    "type": "coupling",
                    "message": "实空间电荷/电势分布依赖相关输出开关（例如 out_chg）以生成可后处理的网格数据",
                    "because": ["可视化/后处理通常需要导出到实空间网格文件（cube 等）"],
                    "needs": ["realspace_charge_cube"],
                    "adds_keys": ["out_chg"]
                }
            ]
        },
        "导出结果文件（电荷密度/波函数等）": {
            "input": {"required_keys": [], "recommended_keys": ["out_chg"], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {
                    "realspace_charge_cube": True
                },
                "produces": {}
            },
            "note": "需要导出电荷密度/波函数等结果文件",
            "note_items": [
                {
                    "id": "realspace_cube_depends_on_output_keys",
                    "type": "coupling",
                    "message": "实空间电荷/电势分布依赖相关输出开关（例如 out_chg）以生成可后处理的网格数据",
                    "because": ["可视化/后处理通常需要导出到实空间网格文件（cube 等）"],
                    "needs": ["realspace_charge_cube"],
                    "adds_keys": ["out_chg"]
                }
            ]
        }
    },
    "k_scheme": {
        "k点：只算Γ点（Gamma-only）": {
            "input": {
                "required_keys": ["gamma_only"],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {
                "required_keys": [],
                "recommended_keys": [],
                "spec": {"filename": "KPT", "mode": "Mesh"}
            },
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note_items": [
                {
                    "id": "gamma_only_info",
                    "type": "tip",
                    "message": "Gamma-only 模式，只计算 Γ 点"
                },
                {
                    "id": "k_gamma_only_couples_input_and_sampling",
                    "type": "coupling",
                    "message": "Gamma-only 通过 gamma_only 将采样退化为仅 Γ 点，适用于非周期/大超胞粗采样场景",
                    "because": ["k 点大幅减少能显著降成本，但对金属/小胞可能不够准确"],
                    "adds_keys": ["gamma_only"]
                }
            ]
        },
        "k点：自动（按密度/间距）": {
            "input": {
                "required_keys": ["kspacing"],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {
                "required_keys": [],
                "recommended_keys": [],
                "spec": {"filename": "KPT", "mode": "Mesh", "optional": True}
            },
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "自动 k 点间距",
            "note_items": [
                {
                    "id": "kspacing_controls_kmesh_density",
                    "type": "coupling",
                    "message": "kspacing 直接控制 k 网格密度：更小的 kspacing -> 更密的 k 网格 -> 更高精度/更高开销",
                    "because": ["k 点密度决定布里渊区积分精度，能量/力/应力都可能受影响"],
                    "adds_keys": ["kspacing"]
                }
            ]
        },
        "k点：我有K点文件（KPT）": {
            "input": {
                "required_keys": ["kpoint_file"],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {
                "required_keys": [],
                "recommended_keys": [],
                "spec": {"filename": "KPT", "mode": "Mesh"}
            },
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "使用用户提供的 KPT 文件",
            "note_items": [
                {
                    "id": "kpt_file_overrides_auto_kmesh",
                    "type": "tip",
                    "message": "当使用 kpoint_file/KPT 文件时，k 点采样由文件内容决定，通常会覆盖自动 k 网格设定",
                    "because": ["KPT 文件是显式指定采样方案的来源"]
                }
            ]
        }
    },
    "system_form": {
        "块体晶体/固体（周期）": {
            "input": {
                "required_keys": [],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {
                "required_keys": [],
                "recommended_keys": [],
                "spec": {}
            },
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "块体晶体，不直接影响 INPUT"
        },
        "表面/薄膜（slab）": {
            "input": {
                "required_keys": [],
                "recommended_keys": [],
                "conditional_keys": [
                    {
                        "when": {"method_options": ["加外电场/门控（E-field/Gate）"]},
                        "add_keys": ["efield_flag"],
                        "note": "仅当选择 E-field/Gate 时设置"
                    },
                    {
                        "when": {"has_dipole": True},
                        "add_keys": ["dip_cor_flag"],
                        "note": "仅当非对称 slab/有偶极时设置"
                    }
                ]
            },
            "kpt": {
                "required_keys": [],
                "recommended_keys": [],
                "spec": {}
            },
            "stru": {
                "required_keys": [],
                "recommended_keys": []
            },
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note_items": [
                {
                    "id": "slab_coupling_common",
                    "type": "coupling",
                    "message": "slab 体系常见需要对称性关闭、偶极修正、可能考虑 vdW",
                    "because": ["表面体系通常需要关闭对称性，非对称 slab 需要偶极修正，vdW 对表面体系重要"],
                    "adds_keys": ["symmetry", "dip_cor_flag", "vdw_method", "efield_flag"]
                },
                {
                    "id": "slab_symmetry_dipole_vdw_bundle",
                    "type": "coupling",
                    "message": "slab 体系常见需要：关闭对称性（symmetry）、可能做偶极修正（dip_cor_flag）、可能加 vdW（vdw_method）、以及按需外电场（efield_flag）",
                    "because": ["表面/薄膜经常是非中心对称；偶极会影响真空方向电势；vdW 对层状/吸附常重要"],
                    "adds_keys": ["symmetry", "dip_cor_flag", "vdw_method", "efield_flag"]
                }
            ]
        },
        "纳米线/链（1D）": {
            "input": {
                "required_keys": [],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {
                "required_keys": [],
                "recommended_keys": [],
                "spec": {}
            },
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "一维体系"
        },
        "分子/团簇（非周期）": {
            "input": {
                "required_keys": ["symmetry", "gamma_only"],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {
                "required_keys": [],
                "recommended_keys": [],
                "spec": {"filename": "KPT", "mode": "Mesh"}
            },
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note_items": [
                {
                    "id": "molecule_coupling",
                    "type": "coupling",
                    "message": "非周期体系常使用 Gamma-only 且关闭对称性",
                    "because": ["非周期体系没有周期性，只需计算 Γ 点，且通常关闭对称性"],
                    "adds_keys": ["gamma_only", "symmetry"]
                },
                {
                    "id": "molecule_gamma_symmetry_bundle",
                    "type": "coupling",
                    "message": "非周期体系通常采用 Gamma-only 并关闭对称性，以避免不必要的 k 点与对称性约束",
                    "because": ["团簇/分子没有周期性；对称性与 k 网格会带来额外假设"],
                    "adds_keys": ["gamma_only", "symmetry"]
                }
            ]
        },
        "不确定体系类型（你帮我判断）": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "默认按块体处理"
        }
    },
    "method_options": {
        "考虑磁性（自旋极化）": {
            "input": {
                "required_keys": ["nspin"],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "自旋极化计算",
            "note_items": [
                {
                    "id": "spin_polarized_requires_nspin",
                    "type": "coupling",
                    "message": "考虑磁性（自旋极化）需要设置 nspin，以启用自旋通道",
                    "because": ["不开 nspin 无法描述自旋分裂与磁矩"],
                    "adds_keys": ["nspin"]
                }
            ]
        },
        "考虑自旋轨道耦合（SOC）": {
            "input": {
                "required_keys": ["lspinorb"],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note_items": [
                {
                    "id": "validate_soc_conflict_with_force",
                    "type": "conflict",
                    "message": "SOC 与 relax/cell-relax/MD 组合可能导致力/应力处理受限，需要用户确认",
                    "because": ["SOC 下无法计算力/应力，无法进行结构优化或 MD"],
                    "adds_keys": ["lspinorb"]
                },
                {
                    "id": "soc_key_enables_relativistic",
                    "type": "coupling",
                    "message": "SOC 通过 lspinorb 打开相对论自旋轨道项，可能改变能带与磁各向异性结果",
                    "because": ["SOC 会引入自旋-轨道耦合项，影响能带细节与简并破缺"],
                    "adds_keys": ["lspinorb"]
                }
            ]
        },
        "加U（DFT+U）": {
            "input": {
                "required_keys": ["dft_plus_u"],
                "recommended_keys": ["hubbard_u"],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "需要用户指定 Hubbard U 值",
            "note_items": [
                {
                    "id": "dftu_requires_u_value",
                    "type": "requires",
                    "message": "DFT+U 除了打开 dft_plus_u，通常还需要给出 Hubbard U（例如 hubbard_u）",
                    "because": ["U 值决定强关联校正强度；缺失会导致设置不完整或默认不符合预期"],
                    "adds_keys": ["dft_plus_u", "hubbard_u"]
                }
            ]
        },
        "考虑范德华/弱相互作用（vdW）": {
            "input": {
                "required_keys": ["vdw_method"],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "范德华修正",
            "note_items": [
                {
                    "id": "vdw_method_affects_binding",
                    "type": "coupling",
                    "message": "vdw_method 会改变弱相互作用处理方式，影响层状材料间距、吸附能等",
                    "because": ["不包含 vdW 往往低估束缚/吸附；不同方法会带来系统差异"],
                    "adds_keys": ["vdw_method"]
                }
            ]
        },
        "用混合泛函（Hybrid）": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "暂未实现，留空"
        },
        "加外电场/门控（E-field/Gate）": {
            "input": {
                "required_keys": ["efield_flag"],
                "recommended_keys": [],
                "conditional_keys": []
            },
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "外电场/门控"
        },
        "溶剂环境（隐式溶剂）": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "暂未实现，留空"
        },
        "指定占据/激发态（固定占据）": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "暂未实现，留空"
        }
    },
    "structure_source": {
        "从文件导入结构": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": ["need_file"], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "需要用户提供结构文件"
        },
        "我直接给晶格参数+原子坐标": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "用户手动输入结构"
        },
        "我只有材料名/化学式": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "需要从数据库查找或生成结构"
        },
        "从材料数据库找一个结构": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "需要从数据库查找结构"
        }
    },
    "run_accel": {
        "GPU加速": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "暂未实现，留空"
        },
        "大体系加速求解（PEXSI）": {
            "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
            "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
            "stru": {"required_keys": [], "recommended_keys": []},
            "physics": {
                "requires": {"ground_state_density": False, "k_line_path": False, "realspace_charge_cube": False},
                "produces": {}
            },
            "note": "暂未实现，留空"
        }
    }
}

def get_effect(slot: str, value: str) -> Dict[str, Any]:
    """
    获取单个 value 的 effect
    
    Args:
        slot: slot 名称
        value: option value
    
    Returns:
        effect 字典（如果不存在，返回空 effect）
    """
    if slot not in MAPPING_KB:
        return _empty_effect()
    
    slot_kb = MAPPING_KB[slot]
    if value not in slot_kb:
        return _empty_effect()
    
    return deepcopy(slot_kb[value])

def _empty_effect() -> Dict[str, Any]:
    """返回空的 effect（keys-only 版本）"""
    return {
        "input": {"required_keys": [], "recommended_keys": [], "conditional_keys": []},
        "kpt": {"required_keys": [], "recommended_keys": [], "spec": {}},
        "stru": {"required_keys": [], "recommended_keys": []},
        "physics": {
            "requires": {
                "ground_state_density": False,
                "k_line_path": False,
                "realspace_charge_cube": False
            },
            "produces": {}
        },
        "note_items": [],
        "warnings": [],
        "conflicts": []
    }

def apply_effects(valuelist: Dict[str, Any]) -> Dict[str, Any]:
    """
    聚合所有选中 value 的 effects
    
    Args:
        valuelist: 值列表
    
    Returns:
        聚合后的 effect
    """
    aggregated = _empty_effect()
    
    # 遍历所有 slot
    for slot, value in valuelist.items():
        if slot == "evidence":
            continue
        
        if not isinstance(value, list):
            # single 类型
            if value:
                effect = get_effect(slot, value)
                _merge_effect(aggregated, effect, valuelist)
        else:
            # multi 类型
            for v in value:
                if v:
                    effect = get_effect(slot, v)
                    _merge_effect(aggregated, effect, valuelist)
    
    return aggregated

def _merge_effect(aggregated: Dict[str, Any], effect: Dict[str, Any], valuelist: Dict[str, Any]):
    """合并单个 effect 到聚合 effect（keys-only 版本）"""
    for domain in ["input", "kpt", "stru"]:
        if domain not in aggregated:
            continue
        
        # 合并 required_keys（去重）
        required_keys = effect[domain].get("required_keys", [])
        aggregated[domain]["required_keys"].extend(required_keys)
        aggregated[domain]["required_keys"] = list(set(aggregated[domain]["required_keys"]))
        
        # 合并 recommended_keys（去重）
        recommended_keys = effect[domain].get("recommended_keys", [])
        aggregated[domain]["recommended_keys"].extend(recommended_keys)
        aggregated[domain]["recommended_keys"] = list(set(aggregated[domain]["recommended_keys"]))
        
        # 合并 conditional_keys（需要评估条件）
        if domain == "input":
            for cond in effect[domain].get("conditional_keys", []):
                when = cond.get("when", {})
                if _evaluate_condition(when, valuelist):
                    # 条件满足，添加 keys
                    add_keys = cond.get("add_keys", [])
                    aggregated[domain]["required_keys"].extend(add_keys)
                    aggregated[domain]["required_keys"] = list(set(aggregated[domain]["required_keys"]))
                else:
                    # 条件不满足，保留 conditional_keys 供后续处理
                    aggregated[domain]["conditional_keys"].append(cond)
        
        # 合并 kpt.spec（后写入的覆盖先写入的）
        if domain == "kpt" and "spec" in effect[domain]:
            if effect[domain]["spec"]:
                aggregated[domain]["spec"] = effect[domain]["spec"]
    
    # 合并 physics（逻辑或：任意一个为 True 则结果为 True）
    if "physics" in effect:
        physics_effect = effect["physics"]
        physics_agg = aggregated.setdefault("physics", {
            "requires": {
                "ground_state_density": False,
                "k_line_path": False,
                "realspace_charge_cube": False
            },
            "produces": {}
        })
        # requires: 逻辑或
        for key in ["ground_state_density", "k_line_path", "realspace_charge_cube"]:
            if physics_effect.get("requires", {}).get(key, False):
                physics_agg["requires"][key] = True
        # produces: 合并字典
        physics_agg["produces"].update(physics_effect.get("produces", {}))
    
    # 合并 note_items（去重：按 id）
    if "note_items" in effect:
        existing_ids = {item.get("id") for item in aggregated.get("note_items", [])}
        for item in effect.get("note_items", []):
            item_id = item.get("id")
            if item_id and item_id not in existing_ids:
                aggregated.setdefault("note_items", []).append(item)

def _evaluate_condition(condition: Dict[str, Any], valuelist: Dict[str, Any]) -> bool:
    """评估条件是否满足"""
    if not condition:
        return True
    
    # 检查 task 条件
    if "task" in condition:
        task = valuelist.get("task")
        if task not in condition["task"]:
            return False
    
    # 检查 method_options 条件
    if "method_options" in condition:
        method_options = valuelist.get("method_options", [])
        required_options = condition["method_options"]
        if not any(opt in method_options for opt in required_options):
            return False
    
    # 检查 step 条件（用于 properties=算能带 的 step1/step2）
    if "step" in condition:
        # 这个条件在后续处理 steps 时评估
        return True
    
    # 检查 has_dipole（简化：总是 False，需要用户输入）
    if "has_dipole" in condition:
        return condition["has_dipole"]
    
    return True

def sanitize_effect(aggregated_effect: Dict[str, Any]) -> Dict[str, Any]:
    """
    清理 effect：处理互斥规则和冲突（keys-only 版本）
    
    Args:
        aggregated_effect: 聚合后的 effect
    
    Returns:
        清理后的 effect（添加 warnings/conflicts）
    """
    sanitized = deepcopy(aggregated_effect)
    
    if "warnings" not in sanitized:
        sanitized["warnings"] = []
    if "conflicts" not in sanitized:
        sanitized["conflicts"] = []
    
    # 合并所有 keys（required + recommended）
    all_input_keys = set(sanitized["input"]["required_keys"] + sanitized["input"]["recommended_keys"])
    
    # 互斥规则 1: gamma_only / kspacing / kpoint_file
    has_gamma = "gamma_only" in all_input_keys
    has_kspacing = "kspacing" in all_input_keys
    has_kpoint_file = "kpoint_file" in all_input_keys
    
    if has_gamma:
        # gamma_only 时，移除 kspacing 和 kpoint_file
        if has_kspacing:
            sanitized["warnings"].append("gamma_only 与 kspacing 互斥，已移除 kspacing")
            sanitized["input"]["required_keys"] = [k for k in sanitized["input"]["required_keys"] if k != "kspacing"]
            sanitized["input"]["recommended_keys"] = [k for k in sanitized["input"]["recommended_keys"] if k != "kspacing"]
        if has_kpoint_file:
            sanitized["warnings"].append("gamma_only 与 kpoint_file 互斥，已移除 kpoint_file")
            sanitized["input"]["required_keys"] = [k for k in sanitized["input"]["required_keys"] if k != "kpoint_file"]
            sanitized["input"]["recommended_keys"] = [k for k in sanitized["input"]["recommended_keys"] if k != "kpoint_file"]
    elif has_kspacing:
        # kspacing 时，移除 gamma_only 和 kpoint_file
        if has_gamma:
            sanitized["warnings"].append("kspacing 与 gamma_only 互斥，已移除 gamma_only")
            sanitized["input"]["required_keys"] = [k for k in sanitized["input"]["required_keys"] if k != "gamma_only"]
            sanitized["input"]["recommended_keys"] = [k for k in sanitized["input"]["recommended_keys"] if k != "gamma_only"]
        if has_kpoint_file:
            sanitized["warnings"].append("kspacing 与 kpoint_file 互斥，已移除 kpoint_file")
            sanitized["input"]["required_keys"] = [k for k in sanitized["input"]["required_keys"] if k != "kpoint_file"]
            sanitized["input"]["recommended_keys"] = [k for k in sanitized["input"]["recommended_keys"] if k != "kpoint_file"]
    elif has_kpoint_file:
        # kpoint_file 时，移除 gamma_only 和 kspacing
        if has_gamma:
            sanitized["warnings"].append("kpoint_file 与 gamma_only 互斥，已移除 gamma_only")
            sanitized["input"]["required_keys"] = [k for k in sanitized["input"]["required_keys"] if k != "gamma_only"]
            sanitized["input"]["recommended_keys"] = [k for k in sanitized["input"]["recommended_keys"] if k != "gamma_only"]
        if has_kspacing:
            sanitized["warnings"].append("kpoint_file 与 kspacing 互斥，已移除 kspacing")
            sanitized["input"]["required_keys"] = [k for k in sanitized["input"]["required_keys"] if k != "kspacing"]
            sanitized["input"]["recommended_keys"] = [k for k in sanitized["input"]["recommended_keys"] if k != "kspacing"]
    
    return sanitized

