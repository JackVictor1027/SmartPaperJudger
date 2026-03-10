"""
使用示例和测试用例集

演示如何使用 smart-paper-judger-nlp 模块，包含全面的Python知识点测试用例。
"""

# 注意：首次运行会自动下载BERT模型，需要网络连接
# 如果需要离线使用，请提前下载模型到 models/ 目录

from smart_paper_judger_nlp import PaperGrader, GradingInput


# =============================================================================
# 主观解答题测试用例 (Description Questions)
# =============================================================================

def test_gil_question():
    """测试1：GIL全局解释器锁"""
    print("=" * 60)
    print("【解答题1】Python GIL全局解释器锁")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="description",
        question="为什么Python不能实现真正的多线程？请详细说明GIL的作用机制。",
        answer="""不知道""",
        reference_answer="""Python由于全局解释器锁（GIL）的存在，无法实现真正的多线程并行执行。
GIL确保同一时刻只有一个线程执行Python字节码，这限制了CPU密集型任务的并行性能。
但对于I/O密集型任务，多线程仍有价值。实现真正并行应使用多进程。""",
        scoring_points=[
            "必须提到GIL（全局解释器锁）",
            "要说明GIL的作用机制（同一时刻只有一个线程执行）",
            "要区分CPU密集型和I/O密集型任务",
            "要提到多进程作为替代方案",
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"考生答案: {input_data.answer[:50]}...")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    if result.details:
        print(f"  各维度得分:")
        for key, value in result.details.items():
            print(f"    - {key}: {value}")
    print()


def test_mutable_immutable_question():
    """测试2：可变与不可变类型"""
    print("=" * 60)
    print("【解答题2】Python可变与不可变类型")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="description",
        question="请解释Python中可变类型和不可变类型的区别，并举例说明。",
        answer="""Python中可变类型和不可变类型的区别在于对象创建后是否可以修改。

不可变类型包括：int、float、str、tuple、frozenset等。这些对象一旦创建就不能修改。
例如：a = 100，然后a = 200，实际上是创建了一个新的整数对象，而不是修改原对象。

可变类型包括：list、dict、set等。这些对象创建后可以修改其内容。
例如：lst = [1, 2, 3]，然后lst.append(4)，列表对象还是原来的，只是内容变了。

这个区别在函数传参时很重要：不可变类型传值，可变类型传引用。""",
        reference_answer="""Python中可变类型和不可变类型的核心区别在于对象创建后是否可以原地修改。

不可变类型：int、float、str、tuple、frozenset。创建后不能修改，修改会创建新对象。
可变类型：list、dict、set。创建后可以原地修改内容。

函数传参时，不可变类型类似传值（不会影响原对象），可变类型类似传引用（会影响原对象）。""",
        scoring_points=[
            "要明确指出不可变类型的例子（int/str/tuple等）",
            "要明确指出可变类型的例子（list/dict/set等）",
            "要说明两者的核心区别（创建后能否修改）",
            "要提到函数传参的影响",
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"考生答案: {input_data.answer[:80]}...")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    if result.details:
        print(f"  各维度得分: {result.details}")
    print()


def test_deepcopy_question():
    """测试3：深拷贝与浅拷贝"""
    print("=" * 60)
    print("【解答题3】Python深拷贝与浅拷贝")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="description",
        question="请解释Python中浅拷贝和深拷贝的区别，并说明何时需要使用深拷贝。",
        answer="""浅拷贝和深拷贝的区别在于对嵌套对象的复制方式。

浅拷贝（copy.copy()）：只复制对象本身，对于嵌套的对象只复制引用。
如果修改嵌套对象，原对象和拷贝对象都会受影响。常见的浅拷贝方式：
- 列表的copy()方法：lst.copy()
- 切片操作：lst[:]
- copy.copy()函数

深拷贝（copy.deepcopy()）：递归复制对象及其所有嵌套对象。
修改嵌套对象不会影响原对象。

何时使用深拷贝：
1. 当对象包含嵌套的可变对象（如列表的列表）
2. 需要完全独立的副本，互不影响
3. 避免修改副本时影响原对象""",
        reference_answer="""浅拷贝只复制对象本身，嵌套对象只复制引用。深拷贝递归复制所有嵌套对象。
深拷贝用于需要完全独立副本的场景，特别是包含嵌套可变对象时。""",
        scoring_points=[
            "要说明浅拷贝只复制引用",
            "要说明深拷贝递归复制所有对象",
            "要指出何时需要深拷贝（嵌套可变对象）",
            "最好能举例说明",
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"考生答案: {input_data.answer[:80]}...")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_decorator_question():
    """测试4：装饰器"""
    print("=" * 60)
    print("【解答题4】Python装饰器原理")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="description",
        question="请解释Python装饰器的工作原理，并说明装饰器的应用场景。",
        answer="""Python装饰器本质上是一个函数，它接受一个函数作为参数，返回一个新的函数。

装饰器的语法@decorator等价于：func = decorator(func)

工作原理：
1. 定义装饰器函数，接收被装饰函数作为参数
2. 在装饰器内部定义包装函数wrapper
3. 在wrapper中添加额外功能，然后调用原函数
4. 返回wrapper函数

装饰器的应用场景：
1. 日志记录：记录函数调用信息
2. 性能测试：计算函数执行时间
3. 权限验证：检查用户是否有权限执行操作
4. 缓存：缓存函数结果避免重复计算（如@lru_cache）
5. 重试机制：函数失败时自动重试
6. 单例模式：确保类只有一个实例""",
        reference_answer="""装饰器是接受函数并返回新函数的高阶函数。用于在不修改原函数代码的情况下添加额外功能。
常见应用包括日志、性能测试、权限验证、缓存等。""",
        scoring_points=[
            "要说明装饰器是高阶函数（接受函数返回函数）",
            "要解释@语法的作用",
            "要列举至少3个应用场景",
            "最好能说明装饰器链的执行顺序",
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"考生答案: {input_data.answer[:80]}...")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_generator_question():
    """测试5：生成器与迭代器"""
    print("=" * 60)
    print("【解答题5】生成器与迭代器")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="description",
        question="请解释Python中生成器和迭代器的区别，以及生成器的优势。",
        answer="""迭代器是实现了__iter__和__next__方法的对象，可以通过next()函数逐个获取元素。
迭代器维护一个状态，每次调用next()返回下一个值，直到抛出StopIteration异常。

生成器是一种特殊的迭代器，使用yield关键字或者生成器表达式创建。
生成器的优势：
1. 延迟计算（Lazy Evaluation）：只在需要时才计算值，节省内存
2. 代码简洁：用yield实现迭代逻辑比手动创建迭代器类更简洁
3. 无限序列：可以表示无限长的序列，如计数器
4. 流式处理：适合处理大文件，不需要一次性加载到内存

yield的作用：
1. 保存当前函数的执行状态
2. 返回值给调用者
3. 下次调用时从上次yield位置继续执行""",
        reference_answer="""迭代器是实现__iter__和__next__的对象。生成器是使用yield创建的特殊迭代器。
生成器优势：延迟计算节省内存、代码简洁、适合流式处理大文件。""",
        scoring_points=[
            "要说明迭代器需要实现__iter__和__next__",
            "要说明生成器使用yield创建",
            "要列举生成器的优势（内存/代码/流式）",
            "要解释yield的作用",
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"考生答案: {input_data.answer[:80]}...")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_gc_question():
    """测试6：垃圾回收机制"""
    print("=" * 60)
    print("【解答题6】Python垃圾回收机制")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="description",
        question="请解释Python的垃圾回收机制，包括引用计数和循环垃圾回收。",
        answer="""Python的垃圾回收机制主要包括引用计数和循环垃圾回收两种方式。

1. 引用计数（Reference Counting）：
   - 每个对象都有一个引用计数器
   - 当对象被引用时计数+1，引用解除时计数-1
   - 当计数为0时，对象被立即回收
   - 优点：简单高效，实时回收
   - 缺点：无法处理循环引用

2. 循环垃圾回收（Cyclic Garbage Collection）：
   - 用于处理循环引用问题
   - 定期执行，检测容器对象（list/dict/class等）之间的循环引用
   - 使用分代回收策略：分为0代、1代、2代
   - 新对象在0代，存活时间长的对象移到老年代
   - 老年代扫描频率低，新代扫描频率高

3. 弱引用（weakref）：
   - weakref.ref()创建弱引用，不影响对象引用计数
   - 用于缓存或观察对象，避免循环引用""",
        reference_answer="""Python垃圾回收包括引用计数和循环垃圾回收。引用计数实时回收但无法处理循环引用。
循环垃圾回收定期检测并清理循环引用，使用分代策略优化性能。""",
        scoring_points=[
            "要说明引用计数的工作原理",
            "要说明引用计数的优缺点",
            "要解释循环垃圾回收的作用",
            "要提到分代回收策略",
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"考生答案: {input_data.answer[:80]}...")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_mro_question():
    """测试7：MRO方法解析顺序"""
    print("=" * 60)
    print("【解答题7】Python多继承与MRO")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="description",
        question="请解释Python多继承中的MRO（方法解析顺序），以及C3线性化算法的作用。",
        answer="""MRO（Method Resolution Order）是Python中确定多继承时方法调用顺序的规则。

当类存在多个父类时，调用方法时需要确定从哪个父类开始查找。
Python 3使用C3线性化算法计算MRO，确保：
1. 子类优先于父类
2. 同一父类的多个子类按定义顺序
3. 顺序保持一致性（广度优先）

可以使用类名.__mro__或cls.mro()查看MRO列表。

C3线性化算法的问题解决：
- 解决了经典类的深度优先问题
- 避免了菱形继承的二义性
- 确保每个类只出现一次

菱形继承示例：
    A
   / \\
  B   C
   \\ /
    D
D的MRO是D->B->C->A，保证方法调用的一致性。""",
        reference_answer="""MRO是多继承中方法查找的顺序规则。Python 3使用C3线性化算法，确保子类优先、保持一致性。
可用__mro__查看查找顺序，解决菱形继承的二义性问题。""",
        scoring_points=[
            "要说明MRO是方法解析顺序",
            "要提到C3线性化算法",
            "要说明MRO的三个原则",
            "最好能用__mro__举例",
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"考生答案: {input_data.answer[:80]}...")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_context_manager_question():
    """测试8：上下文管理器"""
    print("=" * 60)
    print("【解答题8】上下文管理器with语句")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="description",
        question="请解释Python中上下文管理器的工作原理，以及with语句的优势。",
        answer="""上下文管理器是实现了__enter__和__exit__方法的对象。

工作原理：
1. with语句开始时，调用__enter__方法，返回值赋给as后的变量
2. 执行with代码块中的语句
3. 无论是否发生异常，都会调用__exit__方法
4. __exit__方法接收异常信息（exc_type、exc_val、exc_tb）
5. 如果__exit__返回True，异常被抑制；否则继续传播

with语句的优势：
1. 自动资源管理：确保文件、网络连接等资源正确关闭
2. 异常安全：即使发生异常也能清理资源
3. 代码简洁：比try-finally更简洁
4. 可读性好：清晰表达资源的生命周期

自定义上下文管理器：
- 使用类实现__enter__和__exit__
- 使用@contextlib.contextmanager装饰器（生成器函数）""",
        reference_answer="""上下文管理器实现__enter__和__exit__方法。with语句自动管理资源，确保异常发生时也能正确清理。
优势包括自动资源管理、异常安全、代码简洁。""",
        scoring_points=[
            "要说明__enter__和__exit__的作用",
            "要解释with语句的执行流程",
            "要列举with语句的优势",
            "要说明异常处理机制",
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"考生答案: {input_data.answer[:80]}...")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


# =============================================================================
# 主观编程题测试用例 (Programming Questions)
# =============================================================================

def test_fibonacci_programming():
    """编程题1：斐波那契数列"""
    print("=" * 60)
    print("【编程题1】斐波那契数列")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="programming",
        question="编写一个函数fibonacci(n)，计算斐波那契数列的第n项。",
        answer="""def fibonacci(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a""",
        reference_answer="""def fibonacci(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a""",
        scoring_points=[
            "函数命名规范",
            "正确处理边界条件（n=0,1）",
            "算法逻辑正确",
        ],
        test_cases=[
            {"input": [0], "expected": 0},
            {"input": [1], "expected": 1},
            {"input": [5], "expected": 5},
            {"input": [10], "expected": 55},
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    if result.error_info:
        print(f"  错误信息: {result.error_info.error_message}")
    print()


def test_palindrome_programming():
    """编程题2：回文串判断"""
    print("=" * 60)
    print("【编程题2】回文串判断")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="programming",
        question="编写一个函数is_palindrome(s)，判断字符串s是否是回文串。",
        answer="""def is_palindrome(s):
    s = s.lower().replace(' ', '')
    return s == s[::-1]""",
        reference_answer="""def is_palindrome(s):
    s = ''.join(c.lower() for c in s if c.isalnum())
    return s == s[::-1]""",
        scoring_points=[
            "正确处理大小写",
            "正确处理空格和标点",
            "使用双指针或切片比较",
        ],
        test_cases=[
            {"input": ["racecar"], "expected": True},
            {"input": ["hello"], "expected": False},
            {"input": ["A man a plan a canal Panama"], "expected": True},
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_prime_programming():
    """编程题3：素数判断"""
    print("=" * 60)
    print("【编程题3】素数判断")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="programming",
        question="编写一个函数is_prime(n)，判断n是否是素数。",
        answer="""def is_prime(n):
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    for i in range(3, int(n**0.5) + 1, 2):
        if n % i == 0:
            return False
    return True""",
        reference_answer="""def is_prime(n):
    if n < 2:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True""",
        scoring_points=[
            "正确处理边界条件",
            "优化循环范围到sqrt(n)",
            "正确判断偶数",
        ],
        test_cases=[
            {"input": [2], "expected": True},
            {"input": [17], "expected": True},
            {"input": [1], "expected": False},
            {"input": [100], "expected": False},
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_queue_programming():
    """编程题4：队列实现"""
    print("=" * 60)
    print("【编程题4】用栈实现队列")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="programming",
        question="使用两个栈实现一个队列，支持enqueue和dequeue操作。",
        answer="""class MyQueue:
    def __init__(self):
        self.in_stack = []
        self.out_stack = []

    def enqueue(self, x):
        self.in_stack.append(x)

    def dequeue(self):
        if not self.out_stack:
            while self.in_stack:
                self.out_stack.append(self.in_stack.pop())
        return self.out_stack.pop() if self.out_stack else None


def solution(operations, values):
    q = MyQueue()
    results = []
    for op, v in zip(operations, values):
        if op == "enqueue":
            q.enqueue(v)
            results.append(None)
        elif op == "dequeue":
            results.append(q.dequeue())
    return results""",
        reference_answer="""class MyQueue:
    def __init__(self):
        self.stack1 = []
        self.stack2 = []

    def enqueue(self, x):
        self.stack1.append(x)

    def dequeue(self):
        if not self.stack2:
            while self.stack1:
                self.stack2.append(self.stack1.pop())
        return self.stack2.pop()


def solution(operations, values):
    q = MyQueue()
    results = []
    for op, v in zip(operations, values):
        if op == "enqueue":
            q.enqueue(v)
            results.append(None)
        elif op == "dequeue":
            results.append(q.dequeue())
    return results""",
        scoring_points=[
            "使用两个栈实现",
            "正确实现enqueue操作",
            "正确实现dequeue操作（考虑栈空情况）",
        ],
        test_cases=[
            {
                "input": [["enqueue", "enqueue", "dequeue", "dequeue", "dequeue"], [1, 2, None, None, None]],
                "expected": [None, None, 1, 2, None],
            },
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_decorator_programming():
    """编程题5：实现计时装饰器"""
    print("=" * 60)
    print("【编程题5】实现计时装饰器")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="programming",
        question="编写一个装饰器timer，用于计算函数执行时间。",
        answer="""import time
from functools import wraps

def timer(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        print(f'{func.__name__} took {end - start:.4f} seconds')
        return result
    return wrapper""",
        reference_answer="""import time
def timer(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        print(f'Elapsed: {time.time() - start:.4f}s')
        return result
    return wrapper""",
        scoring_points=[
            "使用装饰器语法",
            "正确计算时间差",
            "保持原函数的返回值",
            "使用functools.wraps（加分）",
        ],
        test_cases=[
            {"input": [], "expected": None},  # 装饰器测试需要特殊处理
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_binary_search_programming():
    """编程题6：二分查找"""
    print("=" * 60)
    print("【编程题6】二分查找")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="programming",
        question="在有序列表中实现二分查找，返回目标元素的索引。",
        answer="""def binary_search(arr, target):
    print("hello world")""",
        reference_answer="""def binary_search(arr, target):
    low, high = 0, len(arr) - 1
    while low <= high:
        mid = (low + high) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1""",
        scoring_points=[
            "正确实现二分查找逻辑",
            "处理边界条件",
            "未找到时返回-1",
        ],
        test_cases=[
            {"input": [[1, 3, 5, 7, 9], 5], "expected": 2},
            {"input": [[1, 3, 5, 7, 9], 1], "expected": 0},
            {"input": [[1, 3, 5, 7, 9], 9], "expected": 4},
            {"input": [[1, 3, 5, 7, 9], 4], "expected": -1},
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_quick_sort_programming():
    """编程题7：快速排序"""
    print("=" * 60)
    print("【编程题7】快速排序")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="programming",
        question="实现快速排序算法。",
        answer="""def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return quick_sort(left) + middle + quick_sort(right)""",
        reference_answer="""def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    pivot = arr[0]
    left = [x for x in arr[1:] if x <= pivot]
    right = [x for x in arr[1:] if x > pivot]
    return quick_sort(left) + [pivot] + quick_sort(right)""",
        scoring_points=[
            "正确实现递归逻辑",
            "正确选择基准元素",
            "处理边界条件",
        ],
        test_cases=[
            {"input": [[3, 1, 4, 1, 5]], "expected": [1, 1, 3, 4, 5]},
            {"input": [[5, 4, 3, 2, 1]], "expected": [1, 2, 3, 4, 5]},
            {"input": [[1]], "expected": [1]},
            {"input": [[1, 2]], "expected": [1, 2]},
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


def test_lru_cache_programming():
    """编程题8：LRU缓存实现"""
    print("=" * 60)
    print("【编程题8】LRU缓存实现")
    print("=" * 60)

    grader = PaperGrader()

    input_data = GradingInput(
        type="programming",
        question="实现一个LRU（最近最少使用）缓存，支持get和put操作。",
        answer="""from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = OrderedDict()

    def get(self, key):
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        return -1

    def put(self, key, value):
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            self.cache.popitem(last=False)


def solution(capacity, operations, values):
    cache = LRUCache(capacity)
    results = []
    for op, v in zip(operations, values):
        if op == "put":
            key, val = v
            cache.put(key, val)
            results.append(None)
        elif op == "get":
            results.append(cache.get(v))
    return results""",
        reference_answer="""from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = OrderedDict()

    def get(self, key):
        if key not in self.cache:
            return -1
        self.cache.move_to_end(key)
        return self.cache[key]

    def put(self, key, value):
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            self.cache.popitem(last=False)


def solution(capacity, operations, values):
    cache = LRUCache(capacity)
    results = []
    for op, v in zip(operations, values):
        if op == "put":
            key, val = v
            cache.put(key, val)
            results.append(None)
        elif op == "get":
            results.append(cache.get(v))
    return results""",
        scoring_points=[
            "使用OrderedDict或类似结构",
            "正确实现get操作",
            "正确实现put操作",
            "容量超限时删除最少使用的项",
        ],
        test_cases=[
            {
                "input": [
                    2,
                    ["put", "put", "get", "put", "get", "get"],
                    [(1, 1), (2, 2), 1, (3, 3), 2, 3],
                ],
                "expected": [None, None, 1, None, -1, 3],
            },
        ],
    )

    result = grader.grade(input_data)
    print(f"问题: {input_data.question}")
    print(f"\n评分结果:")
    print(f"  总分: {result.point}")
    print(f"  评语: {result.review}")
    print()


# =============================================================================
# 主测试运行器
# =============================================================================

def run_all_tests(test_type="all"):
    """
    运行所有测试用例

    Args:
        test_type: 测试类型 - "all", "description", "programming"
    """
    print("\n" + "=" * 60)
    print("开始运行测试用例集")
    print("=" * 60 + "\n")

    # 主观解答题测试列表
    description_tests = [
        test_gil_question,
        test_mutable_immutable_question,
        test_deepcopy_question,
        test_decorator_question,
        test_generator_question,
        test_gc_question,
        test_mro_question,
        test_context_manager_question,
    ]

    # 主观编程题测试列表
    programming_tests = [
        test_fibonacci_programming,
        test_palindrome_programming,
        test_prime_programming,
        test_queue_programming,
        test_decorator_programming,
        test_binary_search_programming,
        test_quick_sort_programming,
        test_lru_cache_programming,
    ]

    # 根据类型运行测试
    if test_type in ["all", "description"]:
        print("\n【开始主观解答题测试】\n")
        for test_func in description_tests:
            try:
                test_func()
            except Exception as e:
                print(f"测试 {test_func.__name__} 出错: {e}\n")

    if test_type in ["all", "programming"]:
        print("\n【开始主观编程题测试】\n")
        for test_func in programming_tests:
            try:
                test_func()
            except Exception as e:
                print(f"测试 {test_func.__name__} 出错: {e}\n")

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60 + "\n")


# =============================================================================
# 单独运行示例
# =============================================================================

def run_single_test():
    """运行单个测试示例"""
    print("运行单个测试示例...\n")

    # 可以修改这里运行特定的测试
    test_fibonacci_programming()


if __name__ == "__main__":
    import sys

    # 根据命令行参数决定运行方式
    if len(sys.argv) > 1:
        test_type = sys.argv[1]
        if test_type == "description":
            run_all_tests("description")
        elif test_type == "programming":
            run_all_tests("programming")
        elif test_type == "single":
            run_single_test()
        else:
            run_all_tests("all")
    else:
        # 默认运行编程题测试
        test_fibonacci_programming()

        # 如需运行所有测试，取消下面的注释
        # run_all_tests("all")
