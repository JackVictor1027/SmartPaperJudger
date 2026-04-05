"""
为 student_paper 表添加 question_order 字段的迁移脚本
运行方式: python -m database.add_question_order_column
"""
import asyncio
import asyncpg


async def migrate():
    conn = await asyncpg.connect(
        host="localhost",
        port=5433,
        user="postgres",
        password="123456",
        database="postgres",
    )

    try:
        # 检查字段是否已存在
        exists = await conn.fetchval("""
            SELECT COUNT(*)
            FROM information_schema.columns
            WHERE table_name = 'student_paper'
              AND column_name = 'question_order'
        """)

        if exists:
            print("question_order 字段已存在，跳过迁移")
            return

        await conn.execute("""
            ALTER TABLE student_paper
            ADD COLUMN question_order TEXT
        """)

        await conn.execute("""
            COMMENT ON COLUMN student_paper.question_order IS '每位考生的题目乱序排列（JSON数组，存储question_id的顺序）'
        """)

        print("迁移成功：已为 student_paper 表添加 question_order 字段")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(migrate())
