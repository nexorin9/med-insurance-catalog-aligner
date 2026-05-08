"""CLI 入口 - 使用 click 框架实现命令行接口"""
import json
import os
import sys
from typing import Optional

import click

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 导入日志配置模块
from logging_config import get_logger, setup_logging
from src.engine import AlignmentEngine
from src.loaders import HisDrugLoader, MedicareDrugLoader

# 初始化日志配置（默认 INFO 级别）
logger = setup_logging(level='INFO')


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """医保目录对码自动纠正工具

    对接 HIS 药品字典和医保目录，用模糊匹配引擎自动对齐药品编码，
    输出候选映射表及置信度评分。

    \b
    适用角色：医保经办人员、信息科药品管理员
    常见场景：
      - 新药品进医保后快速匹配HIS编码
      - 医保目录更新后批量重新对码
      - 对账差异溯源与申诉材料初稿

    \b
    使用示例：
      # 执行对齐（默认阈值0.5，表格输出）
      align --his-input data/his.json --medicare-input data/medicare.json

      # 高置信度筛选（阈值0.8）
      align -i data/his.json -m data/medicare.json -t 0.8

      # 输出JSON格式到文件
      align -i data/his.json -m data/medicare.json -o result.json -f json

      # CSV格式导出（便于Excel处理）
      align -i data/his.json -m data/medicare.json -f csv -o mappings.csv

      # 统计双方数据规模（不执行对齐）
      stats -i data/his.json -m data/medicare.json

      # 初始化台账数据库
      init-db -d ledger.db
    """
    pass


@cli.command('align')
@click.option('--his-input', '-i', required=True, help='HIS 药品字典文件路径（支持 JSON/CSV 格式）')
@click.option('--medicare-input', '-m', required=True, help='医保目录文件路径（支持 JSON/CSV 格式）')
@click.option('--output', '-o', default=None, help='输出文件路径（默认输出到屏幕）')
@click.option('--threshold', '-t', default=0.5, type=float, help='置信度阈值（0.0-1.0），低于该阈值的匹配结果将被过滤，默认 0.5')
@click.option('--format', '-f', type=click.Choice(['json', 'csv', 'table']), default='table', help='输出格式：json（结构化数据，便于程序处理）、csv（表格数据，便于Excel打开）、table（默认，终端友好）')
@click.option('--log-level', '-l', type=click.Choice(['DEBUG', 'INFO', 'WARNING', 'ERROR']), default='INFO', help='日志级别')
@click.option('--progress/--no-progress', default=False, help='显示批量对齐进度条')
def align(his_input: str, medicare_input: str, output: Optional[str], threshold: float, format: str, log_level: str, progress: bool):
    """执行药品目录对齐

    \b
    工作流程：
    1. 加载 HIS 药品字典（编码、名称、规格、生产企业）
    2. 加载医保目录（医保编码、药品名称、规格、剂型）
    3. 标准化处理（统一空格、提取剂型关键词）
    4. 模糊匹配（名称→规格→企业 三级匹配）
    5. 置信度评分（高≥0.8 / 中≥0.5 / 低<0.5）
    6. 输出候选映射表及置信度评分

    \b
    输出说明：
    - 高置信度（≥0.8）：可直接使用，建议人工复核后确认
    - 中置信度（≥0.5）：需人工确认，存在规格或企业差异
    - 低置信度（<0.5）：建议人工处理，可能存在品种差异
    - 未匹配：无法在医保目录中找到对应条目
    """
    # 配置日志级别
    setup_logging(level=log_level)
    log = get_logger(__name__)
    log.info("开始执行药品目录对齐")
    log.debug(f"HIS 数据: {his_input}, 医保目录: {medicare_input}, 阈值: {threshold}")

    click.echo(f"正在加载 HIS 药品数据: {his_input}")
    click.echo(f"正在加载医保目录: {medicare_input}")

    try:
        log.debug("初始化对齐引擎")
        engine = AlignmentEngine(confidence_threshold=threshold)

        def progress_callback(current, total):
            log.debug(f"处理进度: {current}/{total}")
            if current % 10 == 0:
                click.echo(f"进度: {current}/{total}")

        log.info("开始加载数据并执行对齐")
        results = engine.align_from_files(his_input, medicare_input, progress_callback, show_progress=progress)
        stats = engine.get_stats(results)

        log.info(f"对齐完成，共处理 {stats['total']} 条记录")
        click.echo(f"\n对齐完成！共 {stats['total']} 条记录")
        click.echo(f"  高置信度: {stats['high']} ({stats['high_ratio']:.1%})")
        click.echo(f"  中置信度: {stats['medium']}")
        click.echo(f"  低置信度: {stats['low']}")
        click.echo(f"  未匹配: {stats['unmatched']}")

        # 输出结果
        if format == 'json':
            output_data = {
                'stats': stats,
                'results': [r.to_dict() for r in results]
            }
            output_str = json.dumps(output_data, ensure_ascii=False, indent=2)
        elif format == 'csv':
            lines = ['his_code,his_name,medicare_code,medicare_name,confidence,level']
            for r in results:
                his_code = r.his_drug.code
                his_name = r.his_drug.name
                med_code = r.medicare_drug.code if r.medicare_drug else ''
                med_name = r.medicare_drug.name if r.medicare_drug else ''
                lines.append(f'{his_code},{his_name},{med_code},{med_name},{r.confidence:.2f},{r.confidence_level}')
            output_str = '\n'.join(lines)
        else:  # table
            lines = [
                f"{'HIS编码':<10} {'HIS名称':<20} {'医保编码':<10} {'医保名称':<20} {'置信度':<8} {'等级'}",
                "-" * 80
            ]
            for r in results:
                his_code = r.his_drug.code[:10]
                his_name = r.his_drug.name[:20]
                med_code = r.medicare_drug.code if r.medicare_drug else ''
                med_name = r.medicare_drug.name[:20] if r.medicare_drug else ''
                conf = f"{r.confidence:.2f}"
                level = r.confidence_level
                lines.append(f"{his_code:<10} {his_name:<20} {med_code:<10} {med_name:<20} {conf:<8} {level}")
            output_str = '\n'.join(lines)

        if output:
            with open(output, 'w', encoding='utf-8') as f:
                f.write(output_str)
            click.echo(f"\n结果已保存到: {output}")
        else:
            click.echo("\n" + output_str)

    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        sys.exit(1)


@cli.command('query')
@click.option('--his-code', '-c', required=True, help='HIS 药品编码（精确匹配）')
@click.option('--db-path', '-d', default=None, help='台账数据库路径，默认为 ./ledger.db')
def query(his_code: str, db_path: Optional[str]):
    """查询已有对齐结果

    \b
    从台账数据库中查询指定 HIS 药品的历史对齐记录，
    便于追踪和追溯历史映射关系。

    \b
    使用示例：
      query -c DRUG001 -d ledger.db
    """
    # 如果有数据库实现的话
    click.echo(f"查询 HIS 编码: {his_code}")

    # 暂时提示功能即将到来
    click.echo("注意：查询功能需要台账数据库支持，当前版本暂未实现。")
    click.echo("请先使用 align 命令生成对齐结果。")


@cli.command('stats')
@click.option('--his-input', '-i', required=True, help='HIS 药品字典文件路径')
@click.option('--medicare-input', '-m', required=True, help='医保目录文件路径')
def stats(his_input: str, medicare_input: str):
    """统计双方数据规模和同名匹配情况

    \b
    用于在对齐前快速了解数据规模，评估匹配难度。
    不执行实际对齐，仅做数据探查。

    \b
    输出指标：
    - HIS 药品总数
    - 医保目录总数
    - 同名匹配数（名称完全相同的条目）

    \b
    使用示例：
      stats -i data/his.json -m data/medicare.json
    """
    try:
        his_loader = HisDrugLoader(his_input)
        medicare_loader = MedicareDrugLoader(medicare_input)

        his_drugs = his_loader.load()
        medicare_drugs = medicare_loader.load()

        click.echo(f"HIS 药品数量: {len(his_drugs)}")
        click.echo(f"医保目录数量: {len(medicare_drugs)}")

        # 简单统计同名匹配
        his_names = set(d.name for d in his_drugs)
        medicare_names = set(d.name for d in medicare_drugs)
        exact_matches = his_names & medicare_names

        click.echo(f"同名匹配（名称完全相同）: {len(exact_matches)}")

    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        sys.exit(1)


@cli.command('init-db')
@click.option('--db-path', '-d', default=None, help='台账数据库路径，默认为 ./ledger.db')
def init_db(db_path: Optional[str]):
    """初始化台账数据库

    \b
    创建对齐结果存储所需的数据库表结构。
    初始化后即可使用 align 命令的台账功能。

    \b
    使用示例：
      init-db -d ledger.db
    """
    try:
        from db.init_db import init_db as init_db_func
        initializer = init_db_func(db_path)
        click.echo(f"数据库初始化完成: {initializer.db_path}")
        click.echo(f"版本: {initializer.get_db_version()}")
        stats = initializer.get_stats()
        click.echo(f"统计: {stats}")
    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        sys.exit(1)


@cli.command('manual-override')
@click.option('--his-code', '-c', required=True, help='HIS 药品编码（精确匹配）')
@click.option('--corrected-medicare-code', '-m', required=True, help='纠正后的医保编码')
@click.option('--db-path', '-d', default=None, help='台账数据库路径，默认为 ./data/aligner.db')
def manual_override(his_code: str, corrected_medicare_code: str, db_path: Optional[str]):
    """手动纠正对齐结果

    \b
    当系统自动对齐结果不准确时，用户可使用此命令手动指定
    正确的医保编码，系统会记录纠正历史。

    \b
    工作流程：
    1. 查询原对齐结果
    2. 记录纠正历史（his_code, 原医保编码, 新医保编码）
    3. 更新对齐结果，标记为人工纠正

    \b
    使用示例：
      # 纠正单条对齐记录
      manual-override -c DRUG001 -m M001 -d ledger.db

      # 查询纠正历史
      history -c DRUG001 -d ledger.db
    """
    try:
        from ledger import LedgerStore

        ledger = LedgerStore(db_path)

        # 先查询原记录
        old_mapping = ledger.get_mapping(his_code)
        if old_mapping:
            click.echo(f"原对齐结果: HIS {his_code} -> 医保 {old_mapping.get('medicare_code', '无')}")
            click.echo(f"  置信度: {old_mapping.get('confidence', 0):.2f} ({old_mapping.get('confidence_level', 'N/A')})")
            click.echo(f"  是否已纠正: {'是' if old_mapping.get('is_manual_corrected') else '否'}")
        else:
            click.echo(f"未找到 HIS 编码 {his_code} 的对齐记录")
            click.echo("提示：可先使用 align 命令生成对齐结果后再纠正")

        # 执行纠正
        success = ledger.update_manual_correction(his_code, corrected_medicare_code)

        if success:
            click.echo("\n纠正成功!")
            click.echo(f"  HIS 编码: {his_code}")
            click.echo(f"  纠正后医保编码: {corrected_medicare_code}")
        else:
            click.echo("\n纠正失败", err=True)
            sys.exit(1)

    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        sys.exit(1)


@cli.command('history')
@click.option('--his-code', '-c', required=True, help='HIS 药品编码（精确匹配）')
@click.option('--db-path', '-d', default=None, help='台账数据库路径，默认为 ./data/aligner.db')
def history(his_code: str, db_path: Optional[str]):
    """查询对齐历史记录

    \b
    查看指定 HIS 药品的对齐变更历史，包括系统自动对齐
    和人工纠正的记录。

    \b
    使用示例：
      history -c DRUG001 -d ledger.db
    """
    try:
        from ledger import LedgerStore

        ledger = LedgerStore(db_path)
        records = ledger.get_history(his_code)

        if not records:
            click.echo(f"未找到 HIS 编码 {his_code} 的历史记录")
            return

        click.echo(f"HIS 编码 {his_code} 的对齐历史:")
        click.echo("-" * 70)

        for i, record in enumerate(records, 1):
            change_type = record.get('change_type', 'unknown')
            type_display = '人工纠正' if change_type == 'manual' else '系统自动'
            click.echo(f"{i}. {type_display}")
            click.echo(f"   原医保编码: {record.get('old_medicare_code', '无')}")
            click.echo(f"   新医保编码: {record.get('new_medicare_code', '无')}")
            click.echo(f"   变更时间: {record.get('changed_at', '未知')}")
            click.echo()

    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        sys.exit(1)


@cli.command('incremental')
@click.option('--his-input', '-i', required=True, help='HIS 药品字典文件路径（支持 JSON/CSV 格式）')
@click.option('--medicare-input', '-m', required=True, help='医保目录文件路径（支持 JSON/CSV 格式）')
@click.option('--output', '-o', default=None, help='输出文件路径（默认输出到屏幕）')
@click.option('--threshold', '-t', default=0.5, type=float, help='置信度阈值（0.0-1.0），低于该阈值的匹配结果将被过滤，默认 0.5')
@click.option('--format', '-f', type=click.Choice(['json', 'csv', 'table']), default='table', help='输出格式：json（结构化数据，便于程序处理）、csv（表格数据，便于Excel打开）、table（默认，终端友好）')
@click.option('--log-level', '-l', type=click.Choice(['DEBUG', 'INFO', 'WARNING', 'ERROR']), default='INFO', help='日志级别')
@click.option('--progress/--no-progress', default=False, help='显示批量对齐进度条')
@click.option('--db-path', '-d', default=None, help='台账数据库路径，默认为 ./data/aligner.db')
def incremental(his_input: str, medicare_input: str, output: Optional[str], threshold: float, format: str, log_level: str, progress: bool, db_path: Optional[str]):
    """增量对齐 - 仅处理新增或变化的条目

    \b
    工作流程：
    1. 读取台账数据库，获取已对齐的 HIS 药品编码
    2. 仅对新增的 HIS 药品执行对齐
    3. 检测医保目录是否有新增条目，如有则重新对齐所有
    4. 保存新的对齐结果到台账

    \b
    适用场景：
    - 日常新增药品的快速对码
    - 医保目录更新后的增量同步

    \b
    输出说明：
    - 高置信度（≥0.8）：可直接使用，建议人工复核后确认
    - 中置信度（≥0.5）：需人工确认，存在规格或企业差异
    - 低置信度（<0.5）：建议人工处理，可能存在品种差异
    - 未匹配：无法在医保目录中找到对应条目
    """
    # 配置日志级别
    setup_logging(level=log_level)
    log = get_logger(__name__)
    log.info("开始执行增量对齐")

    try:
        from ledger import LedgerStore

        ledger = LedgerStore(db_path)

        # 检查是否存在已有台账
        existing_mappings = ledger.get_all_mappings()
        if not existing_mappings:
            click.echo("台账为空，将执行全量对齐而非增量对齐")
            click.echo("如需执行增量对齐，请先使用 align 命令生成初始对齐结果")
            # 退化为全量对齐
            engine = AlignmentEngine(confidence_threshold=threshold)
            results = engine.align_from_files(his_input, medicare_input, show_progress=progress)
        else:
            click.echo(f"检测到已有 {len(existing_mappings)} 条对齐记录")
            click.echo(f"正在加载 HIS 药品数据: {his_input}")
            click.echo(f"正在加载医保目录: {medicare_input}")

            engine = AlignmentEngine(confidence_threshold=threshold)
            results = engine.incremental_align(his_input, medicare_input, ledger, show_progress=progress)

        stats = engine.get_stats(results)
        click.echo(f"\n增量对齐完成！本次新增 {stats['total']} 条记录")
        click.echo(f"  高置信度: {stats['high']} ({stats['high_ratio']:.1%})")
        click.echo(f"  中置信度: {stats['medium']}")
        click.echo(f"  低置信度: {stats['low']}")
        click.echo(f"  未匹配: {stats['unmatched']}")

        # 保存到台账
        if results:
            saved_count = ledger.save_batch(results)
            click.echo(f"已保存 {saved_count} 条新记录到台账")

        # 输出结果
        if format == 'json':
            output_data = {
                'stats': stats,
                'results': [r.to_dict() for r in results]
            }
            output_str = json.dumps(output_data, ensure_ascii=False, indent=2)
        elif format == 'csv':
            lines = ['his_code,his_name,medicare_code,medicare_name,confidence,level']
            for r in results:
                his_code = r.his_drug.code
                his_name = r.his_drug.name
                med_code = r.medicare_drug.code if r.medicare_drug else ''
                med_name = r.medicare_drug.name if r.medicare_drug else ''
                lines.append(f'{his_code},{his_name},{med_code},{med_name},{r.confidence:.2f},{r.confidence_level}')
            output_str = '\n'.join(lines)
        else:  # table
            lines = [
                f"{'HIS编码':<10} {'HIS名称':<20} {'医保编码':<10} {'医保名称':<20} {'置信度':<8} {'等级'}",
                "-" * 80
            ]
            for r in results:
                his_code = r.his_drug.code[:10]
                his_name = r.his_drug.name[:20]
                med_code = r.medicare_drug.code if r.medicare_drug else ''
                med_name = r.medicare_drug.name[:20] if r.medicare_drug else ''
                conf = f"{r.confidence:.2f}"
                level = r.confidence_level
                lines.append(f"{his_code:<10} {his_name:<20} {med_code:<10} {med_name:<20} {conf:<8} {level}")
            output_str = '\n'.join(lines)

        if output:
            with open(output, 'w', encoding='utf-8') as f:
                f.write(output_str)
            click.echo(f"\n结果已保存到: {output}")
        else:
            click.echo("\n" + output_str)

    except Exception as e:
        click.echo(f"错误: {str(e)}", err=True)
        sys.exit(1)


@cli.command('completion')
@click.option('--shell', '-s', type=click.Choice(['bash', 'zsh', 'fish', 'powershell']), required=True, help='目标 Shell 类型')
@click.option('--install/--print', default=False, help='直接安装补全脚本（需要 sudo）或者只打印到标准输出')
def completion(shell: str, install: bool):
    """生成并安装 Shell 自动补全脚本

    \b
    支持 bash、zsh、fish、PowerShell 四种主流 Shell。
    安装后命令补全可以大幅提升使用效率。

    \b
    使用示例：
      # 生成补全脚本（打印到终端）
      align completion --shell bash

      # 一键安装 bash 补全
      align completion --shell bash --install

      # 安装 zsh 补全
      align completion --shell zsh --install
    """
    import os

    # 生成补全脚本
    if shell == 'bash':
        script = _generate_bash_completion()
    elif shell == 'zsh':
        script = _generate_zsh_completion()
    elif shell == 'fish':
        script = _generate_fish_completion()
    elif shell == 'powershell':
        script = _generate_powershell_completion()

    if install:
        # 确定补全脚本安装路径
        if shell == 'bash':
            completions_dir = os.path.expanduser('~/.bash_completion.d')
            os.makedirs(completions_dir, exist_ok=True)
            completion_file = os.path.join(completions_dir, 'align')
        elif shell == 'zsh':
            completions_dir = os.path.expanduser('~/.zsh/completions')
            os.makedirs(completions_dir, exist_ok=True)
            completion_file = os.path.join(completions_dir, '_align')
        elif shell == 'fish':
            completions_dir = os.path.expanduser('~/.config/fish/completions')
            os.makedirs(completions_dir, exist_ok=True)
            completion_file = os.path.join(completions_dir, 'align.fish')
        elif shell == 'powershell':
            completions_dir = os.path.expanduser('~/.powershell/PSCompleters')
            os.makedirs(completions_dir, exist_ok=True)
            completion_file = os.path.join(completions_dir, 'align.ps1')

        # 写入补全脚本
        with open(completion_file, 'w', encoding='utf-8') as f:
            f.write(script)

        click.echo(f"补全脚本已安装到: {completion_file}")

        # 提示用户激活
        if shell == 'bash':
            click.echo("\n请在 ~/.bashrc 中添加以下行以启用补全：")
            click.echo(f"  source {completion_file}")
        elif shell == 'zsh':
            click.echo("\n补全脚本已自动加载（如果 ~/.zshrc 中有 compinit）")
        elif shell == 'fish':
            click.echo("\nFish 补全已自动加载")
        elif shell == 'powershell':
            click.echo("\n请在 $PROFILE 中添加以下行以启用补全：")
            click.echo(f"  . {completion_file}")

    else:
        # 只打印到标准输出
        click.echo(script)
        click.echo("\n使用方法：将上述内容保存到对应的补全目录")


def _generate_bash_completion():
    """生成 bash 补全脚本"""
    return '''# bash completion for align (med-insurance-catalog-aligner)
_align_completion() {
    local cur prev opts
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"

    opts="align query stats init-db manual-override history incremental completion"

    if [[ ${COMP_CWORD} -eq 1 ]] ; then
        COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
        return 0
    fi

    case "${prev}" in
        --his-input|-i)
            compopt -o default -o dirnames
            ;;
        --medicare-input|-m)
            compopt -o default -o dirnames
            ;;
        --output|-o)
            compopt -o default -o dirnames
            ;;
        --threshold|-t)
            ;;
        --format|-f)
            COMPREPLY=( $(compgen -W "json csv table" -- ${cur}) )
            ;;
        --log-level|-l)
            COMPREPLY=( $(compgen -W "DEBUG INFO WARNING ERROR" -- ${cur}) )
            ;;
        --shell|-s)
            COMPREPLY=( $(compgen -W "bash zsh fish powershell" -- ${cur}) )
            ;;
        --db-path|-d)
            compopt -o default -o dirnames
            ;;
        --his-code|-c)
            ;;
        --corrected-medicare-code|-m)
            ;;
        align|query|stats|init-db|manual-override|history|incremental)
            COMPREPLY=( $(compgen -W "--help --version" -- ${cur}) )
            ;;
    esac

    return 0
}
complete -F _align_completion align
'''


def _generate_zsh_completion():
    """生成 zsh 补全脚本"""
    return '''# zsh completion for align (med-insurance-catalog-aligner)
_align() {
    local -a opts cmds
    opts=(
        '--his-input:-i:HIS药品字典文件路径'
        '--medicare-input:-m:医保目录文件路径'
        '--output:-o:输出文件路径'
        '--threshold:-t:置信度阈值(0.0-1.0)'
        '--format:-f:输出格式(json|csv|table)'
        '--log-level:-l:日志级别(DEBUG|INFO|WARNING|ERROR)'
        '--progress:显示进度条'
        '--shell:-s:目标Shell类型'
        '--install:直接安装补全脚本'
        '--db-path:-d:台账数据库路径'
        '--his-code:-c:HIS药品编码'
        '--corrected-medicare-code:纠正后的医保编码'
        '--help:显示帮助'
        '--version:显示版本'
    )
    cmds=('align' 'query' 'stats' 'init-db' 'manual-override' 'history' 'incremental' 'completion')

    _arguments -s -S "${opts[@]}" && return 0

    if (( CURRENT == 2 )); then
        _describe 'commands' cmds
    fi

    return 0
}
compdef _align align
'''


def _generate_fish_completion():
    """生成 fish 补全脚本"""
    return '''# fish completion for align (med-insurance-catalog-aligner)
complete -c align -f -a 'align query stats init-db manual-override history incremental completion'
complete -c align -l his-input -s i -d 'HIS药品字典文件路径'
complete -c align -l medicare-input -s m -d '医保目录文件路径'
complete -c align -l output -s o -d '输出文件路径'
complete -c align -l threshold -s t -d '置信度阈值(0.0-1.0)'
complete -c align -l format -s f -x -a 'json csv table' -d '输出格式'
complete -c align -l log-level -s l -x -a 'DEBUG INFO WARNING ERROR' -d '日志级别'
complete -c align -l progress -d '显示批量对齐进度条'
complete -c align -l shell -s s -x -a 'bash zsh fish powershell' -d '目标Shell类型'
complete -c align -l install -d '直接安装补全脚本'
complete -c align -l db-path -s d -d '台账数据库路径'
complete -c align -l his-code -s c -d 'HIS药品编码'
complete -c align -l corrected-medicare-code -d '纠正后的医保编码'
complete -c align -l help -d '显示帮助'
complete -c align -l version -d '显示版本'
'''


def _generate_powershell_completion():
    """生成 PowerShell 补全脚本"""
    return '''# PowerShell completion for align (med-insurance-catalog-aligner)
$commands = @('align', 'query', 'stats', 'init-db', 'manual-override', 'history', 'incremental', 'completion')
$options = @(
    @{Name='his-input'; ShortName='i'; Description='HIS药品字典文件路径'},
    @{Name='medicare-input'; ShortName='m'; Description='医保目录文件路径'},
    @{Name='output'; ShortName='o'; Description='输出文件路径'},
    @{Name='threshold'; ShortName='t'; Description='置信度阈值(0.0-1.0)'},
    @{Name='format'; ShortName='f'; Description='输出格式(json|csv|table)'},
    @{Name='log-level'; ShortName='l'; Description='日志级别(DEBUG|INFO|WARNING|ERROR)'},
    @{Name='progress'; Description='显示批量对齐进度条'},
    @{Name='shell'; ShortName='s'; Description='目标Shell类型'},
    @{Name='install'; Description='直接安装补全脚本'},
    @{Name='db-path'; ShortName='d'; Description='台账数据库路径'},
    @{Name='his-code'; ShortName='c'; Description='HIS药品编码'},
    @{Name='corrected-medicare-code'; Description='纠正后的医保编码'}
)

Register-ArgumentCompleter -CommandName align -ParameterName * -ScriptBlock {
    param($wordToComplete, $commandAst, $cursorPosition)
    $local:words = $commandAst.CommandElements | Select-Object -Skip 1
    if ($words.Count -eq 1) {
        $commands | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
            [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
        }
    }
}
'''


def main():
    """CLI 入口函数"""
    cli()


if __name__ == '__main__':
    main()
