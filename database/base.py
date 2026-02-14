"""
通用查询基类模块
提供灵活、可复用的数据库操作接口
"""
from typing import Any, TypeVar, Generic, Literal
from dataclasses import dataclass
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, Result
import logging

logger = logging.getLogger(__name__)

T = TypeVar("T")


@dataclass
class QueryCondition:
    """查询条件封装"""

    field: str           # 字段名
    value: Any           # 字段值
    operator: Literal["=", "!=", ">", ">=", "<=", "LIKE", "IN", "NOT IN", "IS NULL", "IS NOT NULL"] = "="
    logic: Literal["AND", "OR"] = "AND"

    def to_sql(self, param_index: int = 0) -> tuple[str, Any]:
        """转换为 SQL 片段和参数"""
        placeholder = f":p_{param_index}"

        match self.operator:
            case "=":
                return f"{self.field} = {placeholder}", {f"p_{param_index}": self.value}
            case "IS NULL":
                return f"{self.field} IS NULL", None
            case "IS NOT NULL":
                return f"{self.field} IS NOT NULL", None
            case "IN":
                if not isinstance(self.value, (list, tuple, set)):
                    self.value = [self.value]
                placeholders = ", ".join([f":p_{param_index}_{i}" for i in range(len(self.value))])
                return f"{self.field} IN ({placeholders})", {
                    f"p_{param_index}_{i}": v for i, v in enumerate(self.value)
                }
            case "NOT IN":
                if not isinstance(self.value, (list, tuple, set)):
                    self.value = [self.value]
                placeholders = ", ".join([f":p_{param_index}_{i}" for i in range(len(self.value))])
                return f"{self.field} NOT IN ({placeholders})", {
                    f"p_{param_index}_{i}": v for i, v in enumerate(self.value)
                }
            case "LIKE":
                return f"{self.field} LIKE {placeholder}", {f"p_{param_index}": self.value}
            case _:
                return f"{self.field} {self.operator} {placeholder}", {f"p_{param_index}": self.value}


@dataclass
class QueryOptions:
    """查询选项"""

    conditions: list[QueryCondition] | None = None
    order_by: str | None = None          # 排序字段，如 "id DESC" 或 "name ASC, created_at DESC"
    limit: int | None = None
    offset: int | None = None
    fields: str | None = None            # 指定返回字段，如 "id, name, email"
    distinct: bool = False
    group_by: str | None = None
    having: str | None = None

    def build_where_clause(self) -> tuple[str, dict]:
        """构建 WHERE 子句"""
        if not self.conditions:
            return "", {}

        parts: list[str] = []
        params: dict = {}
        param_idx = 0
        current_logic = "AND"

        for cond in self.conditions:
            # 如果条件指定了逻辑运算符，更新当前逻辑
            if cond.logic != current_logic:
                current_logic = cond.logic

            sql_part, cond_params = cond.to_sql(param_idx)
            if sql_part:
                parts.append(sql_part)
                if cond_params:
                    if isinstance(cond_params, dict):
                        params.update(cond_params)
                        param_idx += len(cond_params)
                    else:
                        params[f"param_{param_idx}"] = cond_params
                        param_idx += 1

        # 将条件按逻辑运算符组合
        where_sql = ""
        if parts:
            where_sql = " WHERE " + f" {current_logic} ".join(parts)

        return where_sql, params


@dataclass
class PageResult(Generic[T]):
    """分页结果"""

    items: list[T]           # 当前页数据
    total: int               # 总记录数
    page: int                # 当前页码
    page_size: int           # 每页大小
    total_pages: int         # 总页数

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages

    @property
    def has_prev(self) -> bool:
        return self.page > 1


class BaseQuery:
    """
    通用查询基类

    Features:
        - 原生 SQL 执行
        - 灵活的条件构建
        - 分页支持
        - 事务支持
    """

    def __init__(self, session: AsyncSession):
        self._session = session

    @property
    def session(self) -> AsyncSession:
        return self._session

    async def execute(
        self,
        sql: str,
        params: dict | None = None,
        *,
        fetch: Literal["one", "all", "none"] = "all",
    ) -> Any:
        """
        执行原生 SQL 查询

        Args:
            sql: SQL 语句
            params: 查询参数
            fetch: 返回模式 - "one"(单行), "all"(全部), "none"(不返回)

        Returns:
            fetch="one": dict | None
            fetch="all": list[dict]
            fetch="none": None
        """
        try:
            result: Result = await self._session.execute(text(sql), params or {})

            match fetch:
                case "one":
                    row = result.fetchone()
                    return dict(row._mapping) if row else None
                case "all":
                    rows = result.fetchall()
                    return [dict(row._mapping) for row in rows]
                case "none":
                    return None

        except Exception as e:
            logger.error(f"SQL execution error: {e}\nSQL: {sql}\nParams: {params}")
            raise

    async def select(
        self,
        table: str,
        options: QueryOptions | None = None,
    ) -> list[dict]:
        """
        灵活查询

        Args:
            table: 表名
            options: 查询选项

        Returns:
            查询结果列表
        """
        options = options or QueryOptions()

        # 构建字段列表
        fields = options.fields or "*"

        # 构建 SQL
        sql = f"SELECT {'DISTINCT ' if options.distinct else ''}{fields} FROM {table}"

        # 添加 WHERE 子句
        where_clause, params = options.build_where_clause()
        sql += where_clause

        # 添加 GROUP BY
        if options.group_by:
            sql += f" GROUP BY {options.group_by}"
            if options.having:
                sql += f" HAVING {options.having}"

        # 添加 ORDER BY
        if options.order_by:
            sql += f" ORDER BY {options.order_by}"

        # 添加 LIMIT 和 OFFSET
        if options.limit is not None:
            sql += f" LIMIT {options.limit}"
        if options.offset is not None:
            sql += f" OFFSET {options.offset}"

        return await self.execute(sql, params)

    async def select_one(
        self,
        table: str,
        options: QueryOptions | None = None,
    ) -> dict | None:
        """查询单条记录"""
        options = options or QueryOptions()
        options.limit = 1
        results = await self.select(table, options)
        return results[0] if results else None

    async def count(
        self,
        table: str,
        options: QueryOptions | None = None,
    ) -> int:
        """
        统计记录数

        Args:
            table: 表名
            options: 查询选项（只使用 conditions）

        Returns:
            记录数
        """
        options = options or QueryOptions()
        where_clause, params = options.build_where_clause()

        sql = f"SELECT COUNT(*) as count FROM {table}{where_clause}"
        result = await self.execute(sql, params, fetch="one")
        return result["count"] if result else 0

    async def exists(
        self,
        table: str,
        options: QueryOptions | None = None,
    ) -> bool:
        """检查记录是否存在"""
        return await self.count(table, options) > 0

    async def insert(
        self,
        table: str,
        data: dict | list[dict],
        *,
        returning: str | None = None,
    ) -> Any:
        """
        插入数据

        Args:
            table: 表名
            data: 数据字典或字典列表
            returning: RETURNING 子句，如 "id" 或 "*"

        Returns:
            插入的记录（如果指定 returning）
        """
        is_batch = isinstance(data, list)
        records = data if is_batch else [data]

        if not records:
            return None

        # 获取字段名
        fields = list(records[0].keys())
        placeholders = ", ".join([f":{field}" for field in fields])

        # 构建 SQL
        sql = f"INSERT INTO {table} ({', '.join(fields)}) VALUES ({placeholders})"

        if returning:
            sql += f" RETURNING {returning}"

        # 批量插入需要特殊处理
        if is_batch and returning:
            # 有 RETURNING 时逐条插入
            results = []
            for record in records:
                result = await self.execute(sql, record, fetch="one")
                results.append(result)
            await self._session.commit()
            return results
        elif is_batch:
            # 无 RETURNING 时批量插入
            await self._session.execute(text(sql), records)
            await self._session.commit()
            return None
        else:
            # 单条插入
            result = await self.execute(sql, records[0], fetch="one" if returning else "none")
            await self._session.commit()
            return result

    async def update(
        self,
        table: str,
        data: dict,
        options: QueryOptions | None = None,
        *,
        returning: str | None = None,
    ) -> Any:
        """
        更新数据

        Args:
            table: 表名
            data: 更新字段字典
            options: 查询条件
            returning: RETURNING 子句

        Returns:
            更新的记录数 或 更新后的记录
        """
        options = options or QueryOptions()

        if not options.conditions:
            raise ValueError("Update requires conditions")

        # 构建 SET 子句
        set_clause = ", ".join([f"{field} = :{field}" for field in data.keys()])

        # 构建 WHERE 子句
        where_clause, where_params = options.build_where_clause()

        # 合并参数
        params = {**data, **where_params}

        # 构建 SQL
        sql = f"UPDATE {table} SET {set_clause}{where_clause}"

        if returning:
            sql += f" RETURNING {returning}"
            result = await self.execute(sql, params, fetch="all")
            await self._session.commit()
            return result
        else:
            result = await self.execute(sql, params, fetch="none")
            await self._session.commit()
            return result

    async def delete(
        self,
        table: str,
        options: QueryOptions,
        *,
        returning: str | None = None,
    ) -> Any:
        """
        删除数据

        Args:
            table: 表名
            options: 查询条件
            returning: RETURNING 子句

        Returns:
            删除的记录
        """
        if not options.conditions:
            raise ValueError("Delete requires conditions")

        where_clause, params = options.build_where_clause()
        sql = f"DELETE FROM {table}{where_clause}"

        if returning:
            sql += f" RETURNING {returning}"
            result = await self.execute(sql, params, fetch="all")
            await self._session.commit()
            return result
        else:
            result = await self.execute(sql, params, fetch="none")
            await self._session.commit()
            return result

    async def paginate(
        self,
        table: str,
        page: int = 1,
        page_size: int = 10,
        options: QueryOptions | None = None,
    ) -> PageResult[dict]:
        """
        分页查询

        Args:
            table: 表名
            page: 页码（从 1 开始）
            page_size: 每页大小
            options: 查询选项

        Returns:
            PageResult: 分页结果
        """
        options = options or QueryOptions()

        # 计算总数
        total = await self.count(table, options)
        total_pages = (total + page_size - 1) // page_size if total > 0 else 0

        # 边界检查
        page = max(1, min(page, total_pages)) if total_pages > 0 else 1

        # 应用分页
        options.offset = (page - 1) * page_size
        options.limit = page_size

        # 查询数据
        items = await self.select(table, options)

        return PageResult(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    async def execute_raw(
        self,
        sql: str,
        params: dict | None = None,
    ) -> None:
        """执行原生 SQL（无返回值，用于 DDL 或批量操作）"""
        await self.execute(sql, params, fetch="none")