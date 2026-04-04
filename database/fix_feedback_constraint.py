"""
修复 feedback 表的唯一约束问题

问题描述：
旧的约束 feedback_sid_key 只对 sid 设置唯一约束，导致一个学生只能有一条反馈记录。

解决方案：
删除旧约束，添加正确的联合唯一约束 (sid, exam_id)，使一个学生可以为多个考试生成反馈报告。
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


async def fix_feedback_constraint():
    """执行约束修复"""
    # 先初始化数据库连接
    init_db()

    async for session in get_session():
        try:
            # 1. 检查并删除旧的约束
            print("正在检查旧约束...")
            check_old_constraint = """
                SELECT 1 FROM pg_constraint
                WHERE conname = 'feedback_sid_key'
            """
            result = await session.execute(text(check_old_constraint))
            has_old_constraint = result.fetchone() is not None

            if has_old_constraint:
                print("找到旧约束 feedback_sid_key，正在删除...")
                await session.execute(text("ALTER TABLE feedback DROP CONSTRAINT feedback_sid_key"))
                await session.commit()
                print("[OK] 已成功删除旧约束 feedback_sid_key")
            else:
                print("[OK] 未找到旧约束，可能已被删除")

            # 2. 检查并添加新的联合唯一约束
            print("\n正在检查新约束...")
            check_new_constraint = """
                SELECT 1 FROM pg_constraint
                WHERE conname = 'feedback_sid_exam_id_key'
            """
            result = await session.execute(text(check_new_constraint))
            has_new_constraint = result.fetchone() is not None

            if not has_new_constraint:
                print("正在添加新的联合唯一约束 (sid, exam_id)...")
                await session.execute(
                    text("ALTER TABLE feedback ADD CONSTRAINT feedback_sid_exam_id_key UNIQUE (sid, exam_id)")
                )
                await session.commit()
                print("[OK] 已成功添加联合唯一约束 feedback_sid_exam_id_key")
            else:
                print("[OK] 联合唯一约束已存在")

            # 3. 验证约束
            print("\n正在验证约束...")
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

            # 4. 检查是否有重复数据
            print("\n正在检查是否有重复数据...")
            check_duplicates = """
                SELECT sid, exam_id, COUNT(*) as count
                FROM feedback
                GROUP BY sid, exam_id
                HAVING COUNT(*) > 1
            """
            result = await session.execute(text(check_duplicates))
            duplicates = result.fetchall()

            if duplicates:
                print("\n[WARNING] 警告：发现重复数据：")
                for dup in duplicates:
                    print(f"  sid={dup[0]}, exam_id={dup[1]}, 数量={dup[2]}")
                print("\n请手动清理重复数据后再试。")
            else:
                print("\n[OK] 未发现重复数据")

            print("\n" + "=" * 60)
            print("修复完成！现在一个学生可以为多个考试生成反馈报告了。")
            print("=" * 60)

        except Exception as e:
            print(f"\n[ERROR] 修复过程中出现错误: {e}")
            await session.rollback()
            raise


if __name__ == "__main__":
    print("=" * 60)
    print("开始修复 feedback 表的唯一约束问题")
    print("=" * 60)
    asyncio.run(fix_feedback_constraint())
