"""
删除 feedback 表中不需要的 exam_id 唯一约束

问题描述：
存在一个对 exam_id 单独的唯一约束 feedback_exam_id_key，这会导致一个考试只能有一个学生的反馈记录。
这是不正确的，因为一个考试应该可以有多个学生的反馈记录。

解决方案：
删除 exam_id 的单独唯一约束，只保留 (sid, exam_id) 的联合唯一约束。
"""

import asyncio
import sys
import os
from pathlib import Path

# 设置控制台编码为 UTF-8
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from database import get_session, init_db


async def remove_exam_id_constraint():
    """删除不需要的 exam_id 约束"""
    # 先初始化数据库连接
    init_db()

    async for session in get_session():
        try:
            print("检查约束 feedback_exam_id_key...")
            check_constraint = """
                SELECT 1 FROM pg_constraint
                WHERE conname = 'feedback_exam_id_key'
            """
            result = await session.execute(text(check_constraint))
            has_constraint = result.fetchone() is not None

            if has_constraint:
                print("找到约束 feedback_exam_id_key，正在删除...")
                await session.execute(text("ALTER TABLE feedback DROP CONSTRAINT feedback_exam_id_key"))
                await session.commit()
                print("[OK] 已成功删除约束 feedback_exam_id_key")
            else:
                print("[OK] 未找到约束 feedback_exam_id_key，可能已被删除")

            # 验证剩余的约束
            print("\n验证剩余约束...")
            verify_constraints = """
                SELECT
                    conname AS constraint_name,
                    pg_get_constraintdef(oid) AS constraint_definition
                FROM pg_constraint
                WHERE conrelid = 'feedback'::regclass
                  AND contype = 'u'
                ORDER BY conname
            """
            result = await session.execute(text(verify_constraints))
            constraints = result.fetchall()

            print("\n当前 feedback 表的唯一约束：")
            print("-" * 60)
            for constraint in constraints:
                print(f"约束名称: {constraint[0]}")
                print(f"约束定义: {constraint[1]}")
                print("-" * 60)

            print("\n修复完成！现在数据库结构正确：")
            print("- 一个学生可以对多个考试生成反馈报告")
            print("- 一个考试可以有多个学生的反馈报告")
            print("- 但一个学生对一个考试只能有一条反馈记录")

        except Exception as e:
            print(f"\n[ERROR] 修复过程中出现错误: {e}")
            await session.rollback()
            raise


if __name__ == "__main__":
    print("=" * 60)
    print("删除 feedback 表中不需要的 exam_id 唯一约束")
    print("=" * 60)
    asyncio.run(remove_exam_id_constraint())
