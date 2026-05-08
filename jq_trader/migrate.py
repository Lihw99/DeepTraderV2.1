# migrate.py — 聚宽策略自动迁移工具
# 用法：python migrate.py 原始策略.py -o 迁移后策略.py

import re
import sys
import argparse
from pathlib import Path


def _derive_class_name(code: str, filepath: str = None) -> str:
    """从代码中提取已有类名，或从文件名推导"""
    # 尝试从代码中找已有的 class
    m = re.search(r'^class\s+(\w+)', code, re.MULTILINE)
    if m:
        return m.group(1)
    # 从文件名推导
    if filepath:
        stem = Path(filepath).stem
        stem = re.sub(r'[^a-zA-Z0-9_]', '_', stem)
        if stem and stem[0].isalpha():
            return stem
    return "MyStrategy"


def migrate_code(code: str, class_name: str = "MyStrategy") -> str:
    """
    聚宽策略代码 -> jq_trader 代码
    自动转换 6 处
    """
    lines = code.split('\n')
    result = []

    # 第一行添加 import
    result.append('from jq_trader import JQStrategy, Backtester')
    result.append('')

    # 状态机
    in_class = False
    in_function = None  # "initialize" or "handle_data"

    for line in lines:
        stripped = line.strip()
        original = line

        # 跳过注释行（保留）
        if stripped.startswith('#'):
            result.append(line)
            continue

        # 空行保留
        if stripped == '':
            result.append('')
            continue

        # 计算原始缩进
        raw_indent = len(original) - len(original.lstrip())

        # 检测退出函数体：非空行且顶层缩进（0空格），说明函数体已结束
        if in_function and raw_indent == 0:
            # 但如果是一个新的 def，由下面的 def 匹配处理
            if not re.match(r'^def\s+', stripped):
                in_function = None

        # ===== 处理函数定义 =====
        # def initialize(context): 或 def initialize(self, context):
        if re.match(r'^def\s+initialize\s*\(', stripped):
            if not in_class:
                result.append(f'class {class_name}(JQStrategy):')
                in_class = True
            result.append('    def initialize(self, context):')
            in_function = "initialize"
            continue

        # def handle_data(context, data):
        if re.match(r'^def\s+handle_data\s*\(', stripped):
            result.append('    def handle_data(self, context, data):')
            in_function = "handle_data"
            continue

        # 其他 def xxx(context):
        if re.match(r'^def\s+\w+\s*\(context\):', stripped):
            func_name = re.search(r'^def\s+(\w+)', stripped).group(1)
            result.append('    ' + line.lstrip().replace(f'(context):', f'(self, context):'))
            in_function = func_name
            continue

        # ===== 处理函数体内的代码 =====
        if in_function in ("initialize", "handle_data") or in_class:
            # g.xxx -> self.g.xxx (多种模式)
            if 'self.g.' not in line:
                line = re.sub(r'\bg\.', 'self.g.', line)
                line = re.sub(r'\(g\.', '(self.g.', line)

            # context.portfolio.positions[xxx] -> self.get_position(xxx)
            if 'context.portfolio.positions[' in line:
                match = re.search(r'context\.portfolio\.positions\[(.+?)\]', line)
                if match:
                    stock = match.group(1)
                    line = line.replace(
                        f'context.portfolio.positions[{stock}]',
                        f'self.get_position({stock})'
                    )

            # attribute_history(xxx, count, ...) -> self.history(count, ..., df=True)
            if 'attribute_history(' in line:
                # 提取第二个参数（支持数字和变量表达式）
                cm = re.search(r'attribute_history\(([^,]+),\s*([^,)]+(?:\([^)]*\)[^,)]*)?)', line)
                if cm:
                    count = cm.group(2).strip()
                    # 尝试提取fields参数
                    fields_match = re.search(r'fields\s*=\s*(\[.*?\]|["\'][^"\']+["\'])', line)
                    if fields_match:
                        raw_fields = fields_match.group(1)
                        fields_str = raw_fields
                    else:
                        fields_str = '"close"'
                    line = re.sub(
                        r'attribute_history\([^)]+\)',
                        f'self.history({count}, fields={fields_str}, df=True)',
                        line
                    )
                    if 'unit=' in line:
                        line = re.sub(r',?\s*unit="[^"]*"', '', line)

            # 聚宽裸函数 -> self.method（跳过已有 self. 或 xxx. 前缀的情况）
            if not re.search(r'self\.(order_target_percent|order_target_value|order_target|order_value|order|log)\(', line):
                line = re.sub(r'(?<![\w.])(order_target_percent|order_target_value|order_target|order_value|order|log)\(',
                              r'self.\1(', line)

            # 输出缩进：4 (class体) + raw_indent (保持原始嵌套层级)
            if stripped:
                if raw_indent > 0:
                    result.append(' ' * (4 + raw_indent) + line.lstrip())
                else:
                    result.append('    ' * (in_class and 1 or 0) + line.lstrip())
            continue

        # 默认：原样输出
        result.append(line)

    # 清理连续空行
    final = []
    prev_empty = False
    for line in result:
        if line.strip() == '':
            if not prev_empty:
                final.append(line)
            prev_empty = True
        else:
            final.append(line)
            prev_empty = False

    return '\n'.join(final)


def add_run_block(code: str, class_name: str = "MyStrategy") -> str:
    """添加 Backtester 运行代码"""
    if 'bt.run()' in code or 'Backtester(' in code:
        return code

    run_block = f'''

# ========== 以下为自动添加的运行代码 ==========
if __name__ == "__main__":
    bt = Backtester(
        strategy={class_name},
        stock="000001.SZ",        # 修改为你的股票
        start_date="20200101",    # 修改为你的开始日期
        end_date="20231231",      # 修改为你的结束日期
        initial_cash=1000000,     # 修改为你的初始资金
    )
    bt.run()
'''

    return code + run_block


def main():
    parser = argparse.ArgumentParser(description='聚宽策略 -> jq_trader 自动迁移工具')
    parser.add_argument('input', help='输入文件（聚宽策略.py）')
    parser.add_argument('-o', '--output', help='输出文件路径')
    parser.add_argument('-r', '--run', action='store_true', help='自动添加运行代码')
    parser.add_argument('--class-name', help='策略类名（默认从代码/文件名推导）')

    args = parser.parse_args()

    # 读取输入
    input_path = Path(args.input)
    if not input_path.exists():
        print(f'错误：文件不存在 {args.input}')
        sys.exit(1)

    code = input_path.read_text(encoding='utf-8')
    print(f'读取文件：{args.input}')

    class_name = args.class_name or _derive_class_name(code, str(input_path))
    print(f'策略类名: {class_name}')

    # 迁移
    print('正在进行代码转换...')
    migrated = migrate_code(code, class_name=class_name)

    if args.run:
        print('添加运行代码...')
        migrated = add_run_block(migrated, class_name=class_name)

    # 输出
    if args.output:
        output_path = Path(args.output)
        output_path.write_text(migrated, encoding='utf-8')
        print(f'已保存：{args.output}')
    else:
        print('\n' + '='*60)
        print('迁移结果：')
        print('='*60)
        print(migrated)

    print('\n转换完成！')


if __name__ == "__main__":
    main()
