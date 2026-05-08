# coding=utf-8
"""
反向迁移工具 — jq_trader 策略 -> 聚宽策略
========================================
用法：python reverse_migrate.py 策略文件.py -o 聚宽策略.py

注意：这是一个基于规则的机械转换，不能覆盖所有语法细节。
复杂的策略可能需要手动调整。

更新日志
--------
v2 (2026-05-08):
  - self.sma(period) → mean(attribute_history(context.stock, period, ...))
    支持变量参数（如 self.sma(context.ma_window））和常量参数（如 self.sma(20)）
  - self.get_position(x)["amount"] → context.portfolio.positions[x].amount
    处理字典访问模式转换为属性访问
  - self.order_target_percent / self.order_target_value / self.order_value
    补充支持更多下单 API
  - 修复嵌套 if/elif/else 块的缩进
    使用 block_indent stack 跟踪块层级，正确处理 class 体/方法体/嵌套块的缩进
  - 修复方法体整体缩进（支持 8/12/16 等多层嵌套）
  - 移除 if __name__ == "__main__": 块（聚宽平台不需要）
  - .SZ/.SH → .XSHE/.XSHG 股票代码后缀转换
  - 跳过 jq_trader import 语句

  调试记录（问题 -> 根因 -> 修复）：
    - 方法体内代码全部变成 4 空格缩进
      原因：Python 闭包规则，while 循环内的 method_indent = vi + 4 创建了新局部变量
      修复：用 method_indent = [0] 列表包装，突破局部作用域
    - 嵌套 if 块内语句缩进比外层多 4 空格（应为 8）
      原因：output_vi = vi - method_indent[0] + 4 公式在方法体内错误地以 method_indent 为基准
      修复：用 block_indent stack 替代 method_indent，栈顶存储当前块头 vi，栈底=方法体 vi
    - 方法退出后（空行），后续 elif 缩进变成 class 级别（4 空格）
      原因：block_indent 在空行处理时错误 pop，导致残留
      修复：空行跳过时不处理 block_indent；用前一行空白标志 prev_blank 区分方法级和类级 elif
v1 (2026-05-07): 初始版本，支持基础 API 转换
"""

import re
import sys
import argparse
from pathlib import Path


def _visual_indent(line: str) -> int:
    """计算视觉缩进（tab=4空格）"""
    indent = 0
    for ch in line:
        if ch == '\t':
            indent = (indent // 4 + 1) * 4
        elif ch == ' ':
            indent += 1
        else:
            break
    return indent


def reverse_migrate_code(code: str) -> str:
    """
    jq_trader 代码 -> 聚宽策略代码
    主要转换：
      - class Xxx(JQStrategy): -> class Xxx:
      - def initialize(self, context): -> def initialize(context):
      - def handle_data(self, context, data): -> def handle_data(context, data):
      - self.g.xxx -> g.xxx
      - self.order(...) -> order(...)
      - self.get_position(xxx) -> context.portfolio.positions[xxx]
      - self.get_position(xxx)["amount"] -> context.portfolio.positions[xxx].amount
      - self.sma(period) -> mean(attribute_history(...))
      - self.history(count, fields="close") -> attribute_history(context.stock, count, fields=["close"])
      - 移除 if __name__ == "__main__": 块
      - context.stock 的 .SZ/.SH 后缀改为聚宽格式 .XSHE/.XSHG
    """
    lines = code.split('\n')
    result = []

    if re.search(r'^def\s+initialize\s*\(\s*context\s*[,)]', code, re.MULTILINE):
        print("  [警告] 该文件可能已经是聚宽格式，跳过主要转换")

    skip_main_block = False
    # block_indent stack: 跟踪嵌套块层级
    #   block_indent[0] = class/method 基准 vi
    #   block_indent[-1] = 当前块头的 vi
    block_indent = [4]

    i = 0
    while i < len(lines):
        orig = lines[i]
        vi = _visual_indent(orig)
        stripped = orig.strip()
        content = orig.lstrip()

        # ===== 跳过 if __name__ == "__main__": 块 =====
        if stripped == 'if __name__ == "__main__":':
            skip_main_block = True
            i += 1
            continue
        if skip_main_block:
            if vi == 0 and stripped:
                skip_main_block = False
            i += 1
            continue

        # ===== 跳过 jq_trader import =====
        if 'from jq_trader import' in orig or 'import jq_trader' in orig:
            i += 1
            continue

        # ===== 处理 class 定义 =====
        if re.match(r'^class\s+\w+\s*\(JQStrategy\)\s*:', stripped):
            cls_name = re.search(r'^class\s+(\w+)', stripped).group(1)
            result.append(f'class {cls_name}:')
            block_indent[:] = [4]  # class 体基准缩进 vi=4
            i += 1
            continue

        # ===== 处理 def initialize / handle_data / 其他方法 ====
        # 仅在 class 体（vi >= 4）且为顶方法定义时触发
        def_match = re.match(r'    def (\w+)\s*\(self,\s*(context.*?)\)\s*:', orig)
        if def_match and vi == 4:
            m_name = def_match.group(1)
            block_indent[:] = [vi]     # 重置 block 栈，以方法 def 行 vi=4 为基准
            if m_name == 'initialize':
                result.append('    def initialize(context):')
            elif m_name == 'handle_data':
                result.append('    def handle_data(context, data):')
            else:
                result.append(f'    def {m_name}(context):')
            i += 1
            continue

        # ===== 跳过空行或顶格内容（class 外） =====
        if vi == 0:
            result.append(orig)
            i += 1
            continue

        # ===== 处理 class 体内容（vi >= 4） =====
        if vi >= 4:
            t = content  # 已去除前导缩进的内容

            # self.get_position(x)["key"] -> context.portfolio.positions[x].key
            t = re.sub(
                r'self\.get_position\(\s*([^)]+?)\s*\)\s*\[\s*["\'](\w+)["\']\s*\]',
                r'context.portfolio.positions[\1].\2',
                t
            )
            # self.get_position(x) -> context.portfolio.positions[x]
            t = re.sub(r'self\.get_position\(\s*([^)]+?)\s*\)', r'context.portfolio.positions[\1]', t)
            # self.get_position() -> context.portfolio.positions[context.stock]
            t = re.sub(r'self\.get_position\(\s*\)', r'context.portfolio.positions[context.stock]', t)

            # self.g.xxx -> g.xxx
            if 'self.g.' in t:
                t = t.replace('self.g.', 'g.')

            # self.order* -> order*
            t = re.sub(r'self\.order_target_percent\(', 'order_target_percent(', t)
            t = re.sub(r'self\.order_target_value\(', 'order_target_value(', t)
            t = re.sub(r'self\.order_target\(', 'order_target(', t)
            t = re.sub(r'self\.order_value\(', 'order_value(', t)
            t = re.sub(r'self\.order\(', 'order(', t)
            t = re.sub(r'self\.log\(', 'log(', t)

            # self.history(count, fields="close")
            if 'self.history(' in t:
                # 提取第一个参数（支持数字和变量表达式）
                cm = re.search(r'self\.history\(\s*([^,)]+(?:\([^)]*\)[^,)]*)?)', t)
                # 提取fields参数（支持 "close" 和 ["close","open"] 两种形式）
                fm_single = re.search(r'fields\s*=\s*["\'](\w+)["\']', t)
                fm_list = re.search(r'fields\s*=\s*(\[.*?\])', t)
                cnt = cm.group(1).strip() if cm else '20'
                if fm_list:
                    fld = fm_list.group(1)
                elif fm_single:
                    fld = fm_single.group(1)
                else:
                    fld = 'close'
                t = re.sub(r'self\.history\([^)]+\)',
                           f'attribute_history(context.stock, {cnt}, unit="1d", fields=["{fld}"])', t)

            # self.sma(period)
            if 'self.sma(' in t:
                pm = re.search(r'self\.sma\(\s*([^),]+?)\s*\)', t)
                if pm:
                    pe = pm.group(1).strip()
                    if pe.isdigit():
                        t = re.sub(r'self\.sma\(\s*\d+\s*\)',
                                   f'mean(attribute_history(context.stock, {pe}, unit="1d", fields=["close"]))', t)
                    else:
                        t = re.sub(r'self\.sma\(\s*([^),]+?)\s*\)',
                                   r'mean(attribute_history(context.stock, \1, unit="1d", fields=["close"]))', t)

            # ===== block_indent stack 管理 =====
            # block_indent: [class_base=4, block_vi, ...]
            # 方法体：vi=8 → 方法 base = vi；方法体内 if vi=8 → if_base = vi
            # output_vi = vi - block_indent[0] + 4
            is_elif = bool(re.match(r'elif\s+', t))
            is_else = bool(re.match(r'else\s*:', t))
            is_block_header = bool(re.match(r'if\s+|elif\s+|else\s*:|while\s+|for\s+|with\s+|try\s*:', t))

            if vi > block_indent[-1]:
                # 进入更深嵌套
                if is_block_header:
                    block_indent.append(vi)
                # else: 不应该发生

            elif vi > 0 and vi < block_indent[-1]:
                # 缩回
                while block_indent and block_indent[-1] > vi:
                    block_indent.pop()
                if not block_indent:
                    block_indent.append(vi)
                if is_block_header and not is_elif:
                    block_indent.append(vi)

            else:  # vi == block_indent[-1] 或 vi == 0
                if vi == 4 and stripped and not is_elif and not is_else and not is_block_header:
                    # 退出方法体后首次 class 级内容（非块头），重置
                    block_indent[:] = [4]
                elif is_else:
                    # else 与其 if 同级：弹出 if，再 push else
                    if len(block_indent) > 1:
                        block_indent.pop()
                    block_indent.append(vi)
                elif is_elif:
                    prev_blank = (i > 0 and lines[i - 1].strip() == '')
                    if prev_blank and len(block_indent) > 1 and block_indent[-1] > 4:
                        # method 级 elif：前一个是嵌套块体 → 弹出到 method 级别
                        block_indent.pop()  # 弹出 body
                        if len(block_indent) > 1 and block_indent[-1] > 4:
                            # 还有更深层级残留 → 弹出
                            block_indent.pop()
                        block_indent.append(vi)
                    elif prev_blank and len(block_indent) > 1 and block_indent[-1] == 4:
                        # class 级 elif：重置到 class 级别
                        block_indent[:] = [4]
                        block_indent.append(vi)
                    elif len(block_indent) > 1:
                        block_indent.pop()
                        block_indent.append(vi)
                    else:
                        block_indent.append(vi)
                elif is_block_header:
                    block_indent.append(vi)
                # else: 同级内容不改变栈

            output_vi = max(vi - block_indent[0] + 4, 4)
            result.append(' ' * output_vi + t)
            i += 1
            continue

        # ===== 其他行（保留原样） =====
        result.append(orig)
        i += 1

    return '\n'.join(result)


def add_stock_suffix(code: str) -> str:
    """将 .SZ/.SH 改为聚宽格式 .XSHE/.XSHG"""
    code = re.sub(r'(\d{6})\.SZ\b', r'\1.XSHE', code)
    code = re.sub(r'(\d{6})\.SH\b', r'\1.XSHG', code)
    return code


def main():
    parser = argparse.ArgumentParser(description='jq_trader 策略 -> 聚宽策略 反向迁移工具')
    parser.add_argument('input', help='输入文件（jq_trader 策略.py）')
    parser.add_argument('-o', '--output', help='输出文件路径')
    parser.add_argument('--stock', default='000001.XSHG', help='聚宽格式的股票代码（默认 000001.XSHG）')
    parser.add_argument('--start-date', default='20200101', help='回测开始日期')
    parser.add_argument('--end-date', default='20231231', help='回测结束日期')
    parser.add_argument('--initial-cash', default='1000000', help='初始资金')

    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f'错误：文件不存在 {args.input}')
        sys.exit(1)

    code = input_path.read_text(encoding='utf-8')
    print(f'读取文件：{args.input}')

    print('正在进行代码转换（jq_trader -> 聚宽）...')
    migrated = reverse_migrate_code(code)
    migrated = add_stock_suffix(migrated)

    if args.output:
        output_path = Path(args.output)
        output_path.write_text(migrated, encoding='utf-8')
        print(f'已保存：{args.output}')
    else:
        print('\n' + '=' * 60)
        print('迁移结果：')
        print('=' * 60)
        print(migrated)

    print('\n转换完成！')
    print()
    print('后续步骤：')
    print('1. 将生成的代码复制到聚宽平台的策略编辑器中')
    print('2. 检查并手动调整以下内容：')
    print('   - self.history() 中的 fields 参数是否正确')
    print('   - g.xxx 全局变量的初始化位置')
    print('   - 股票代码格式确认（000001.XSHG / 000001.XSHE）')
    print('   - self.get_position() 返回的是 Position 对象，不是 dict')
    print('   - 多层嵌套的 elif/else 块缩进是否正确')
    print('3. 在聚宽平台上运行回测验证')


if __name__ == "__main__":
    main()
