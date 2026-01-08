"""端到端测试物理前置条件驱动"""

import sys
import json
from pathlib import Path
from scenario2abacus.pipeline import generate

def test_e2e_band():
    """测试端到端 band 计算"""
    print("=" * 60)
    print("端到端测试：band 计算")
    print("=" * 60)
    
    out_dir = "test_output_e2e_physics"
    
    # 清理旧目录
    if Path(out_dir).exists():
        import shutil
        shutil.rmtree(out_dir)
    
    try:
        valuelist, plan = generate(
            "计算块体晶体的能带结构",
            out_dir,
            use_llm=False,
            has_ground_state_density=False
        )
        
        print(f"\n生成目录: {out_dir}")
        print(f"pipeline.steps 数量: {len(plan.get('pipeline', {}).get('steps', []))}")
        
        # 检查生成的文件
        for step in plan.get('pipeline', {}).get('steps', []):
            step_id = step['id']
            step_dir = Path(out_dir) / step_id
            print(f"\n步骤 {step_id}:")
            print(f"  目录: {step_dir}")
            if step_dir.exists():
                files = list(step_dir.glob("*"))
                print(f"  文件: {[f.name for f in files]}")
            else:
                print(f"  [警告] 目录不存在")
        
        # 检查 plan.json
        plan_file = Path(out_dir) / "plan.json"
        if plan_file.exists():
            plan_data = json.loads(plan_file.read_text(encoding='utf-8'))
            print(f"\nplan.json pipeline.steps:")
            for step in plan_data.get('pipeline', {}).get('steps', []):
                print(f"  - {step['id']}: {step.get('input_patch', {})}")
        
        print("\n[OK] 端到端测试完成")
        
    except Exception as e:
        print(f"\n[FAIL] 端到端测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    test_e2e_band()

