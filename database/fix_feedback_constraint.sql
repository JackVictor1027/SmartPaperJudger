-- 修复 feedback 表的唯一约束问题
-- 问题描述：旧的约束 feedback_sid_key 只对 sid 设置唯一约束，导致一个学生只能有一条反馈记录
-- 解决方案：删除旧约束，添加正确的联合唯一约束 (sid, exam_id)

-- 1. 删除旧的唯一约束（如果存在）
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'feedback_sid_key'
    ) THEN
        ALTER TABLE feedback DROP CONSTRAINT feedback_sid_key;
        RAISE NOTICE '已删除旧的约束 feedback_sid_key';
    ELSE
        RAISE NOTICE '未找到旧约束 feedback_sid_key，可能已被删除';
    END IF;
END $$;

-- 2. 添加正确的联合唯一约束（如果不存在）
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'feedback_sid_exam_id_key'
    ) THEN
        ALTER TABLE feedback ADD CONSTRAINT feedback_sid_exam_id_key UNIQUE (sid, exam_id);
        RAISE NOTICE '已添加新的联合唯一约束 feedback_sid_exam_id_key';
    ELSE
        RAISE NOTICE '联合唯一约束 feedback_sid_exam_id_key 已存在';
    END IF;
END $$;

-- 3. 验证约束是否正确添加
SELECT
    conname AS constraint_name,
    pg_get_constraintdef(oid) AS constraint_definition
FROM pg_constraint
WHERE conrelid = 'feedback'::regclass
  AND contype = 'u'
ORDER BY conname;
