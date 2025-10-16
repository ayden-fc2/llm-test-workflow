#!/usr/bin/env python3
# coding: utf-8

"""
LLM 测试用例生成工作流主入口

功能：
1. 生成 Prompts: 选择被测路径、prompts路径; 生成 NL 风格的 prompts
2. 生成测试代码: 选择prompts路径、LLM-output路径、测试用例代码路径; 批量调用 LLM 生成测试用例，AST提取测试代码
3. 编译运行测试: 选取测试用例代码路径、编译&运行测试用例命令行指令、测试报告路径; 编译&运行测试用例
4. 统计覆盖率: 选取测试用例代码路径、获取覆盖率指令、测试报告路径; 获取覆盖率
5. 生成报告: 处理测试结果并生成统计报告CSV

使用：
    python run.py
"""

import sys
import pathlib
from typing import Dict, Any

# ============================================================
# 配置区（运行前修改这里）
# ============================================================

# ==================== 步骤 1: 生成 Prompts 配置 ====================
STEP1_CONFIG = {
    "source_dir": "./input/defects4c/workspace/output/buggy/ARMmbed___mbedtls/",  # 被测源码目录
    "prompts_dir": "./input/defects4c/workspace/output/prompts/buggy/ARMmbed___mbedtls/",             # Prompt 输出目录
    "language": "cpp",                                # 编程语言
    "test_framework": "gtest",                         # 测试框架
    
    # 方法过滤条件
    "min_complexity": 10,                               # 最小圈复杂度
    
    # Prompt 模板配置
    "template_config": {
        "coverage_target": 90,
        "include_boundary_values": True,
        "include_edge_cases": True,
    }
}

# ==================== 步骤 2: 生成测试代码配置 ====================
STEP2_CONFIG = {
    "prompts_dir": "./output/prompts",      # 输入：Prompt 目录
    "llm_output_dir": "./output/llm_raw",      # 输出：LLM 原始输出
    "tests_dir": "./output/tests",             # 输出：提取后的测试代码
    
    # LLM 调用配置
    "llm_provider": "sk",                      # sk(阿里云) 或 hf(HuggingFace)
    "llm_model": "qwen3-coder-plus",          # 模型名称
    "llm_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "llm_api_key_env": "SK_API_KEY",          # API Key 环境变量名
    
    # 代码提取配置
    "language": "java",                        # 用于 AST 解析
}

# ==================== 步骤 3: 编译运行测试配置 ====================
STEP3_CONFIG = {
    "tests_dir": "./output/tests",             # 测试代码目录
    "source_dir": "../1-MVP/simple-math-parser/src",  # 主源码目录（用于编译）
    "output_dir": "./output/test_run",         # 测试运行输出目录
    "reports_dir": "./output/test_run/reports", # JUnit XML 报告目录
    
    # 编译与运行命令
    "build_main_cmd": "mkdir -p {output_dir}/main && javac -d {output_dir}/main $(find {source_dir} -name '*.java' ! -path '*/test/*')",
    "build_test_cmd": "mkdir -p {output_dir}/test && javac -cp '{output_dir}/main:lib/junit-platform-console-standalone.jar' -d {output_dir}/test $(find {tests_dir} -name '*.java')",
    "run_test_cmd": "java -jar lib/junit-platform-console-standalone.jar -cp '{output_dir}/main:{output_dir}/test' --scan-classpath --reports-dir={reports_dir}",
    
    # 依赖库路径
    "lib_junit_jar": "lib/junit-platform-console-standalone.jar",
}

# ==================== 步骤 4: 统计覆盖率配置 ====================
STEP4_CONFIG = {
    "tests_dir": "./output/tests",             # 测试代码目录
    "source_dir": "../1-MVP/simple-math-parser/src",  # 主源码目录
    "output_dir": "./output/test_run",         # 测试运行目录（复用步骤3）
    "coverage_dir": "./output/coverage",       # 覆盖率报告目录
    
    # JaCoCo 配置
    "jacoco_agent_jar": "lib/jacocoagent.jar",
    "jacoco_cli_jar": "lib/jacococli.jar",
    "jacoco_exec": "./output/coverage/jacoco.exec",
    "jacoco_xml": "./output/coverage/jacoco.xml",
    "jacoco_html": "./output/coverage/html",
    
    # 覆盖率采集命令（在运行测试时附加 -javaagent）
    "run_with_coverage_cmd": "java -javaagent:{jacoco_agent_jar}=destfile={jacoco_exec} -jar lib/junit-platform-console-standalone.jar -cp '{output_dir}/main:{output_dir}/test' --scan-classpath",
    
    # 生成覆盖率报告命令
    "generate_coverage_cmd": "java -jar {jacoco_cli_jar} report {jacoco_exec} --classfiles {output_dir}/main --sourcefiles {source_dir} --xml {jacoco_xml} --html {jacoco_html}",
}

# ==================== 步骤 5: 生成报告配置 ====================
STEP5_CONFIG = {
    "tests_dir": "./output/tests",             # 测试代码目录
    "reports_dir": "./output/test_run/reports", # JUnit XML 报告目录
    "coverage_xml": "./output/coverage/jacoco.xml",  # JaCoCo 覆盖率 XML
    "output_csv": "./output/summary.csv",      # 输出 CSV 路径
    
    # 统计配置
    "source_dir": "../1-MVP/simple-math-parser/src",  # 用于推断被测类/方法
}

# ============================================================
# 工作流步骤函数
# ============================================================

def step1_generate_prompts(config: Dict[str, Any], script_dir: pathlib.Path) -> Dict[str, Any]:
    """
    步骤 1: 生成 NL 风格的 Prompts
    
    输入：被测源码目录
    输出：Prompt 文件
    返回：生成的 prompt 数量和输出目录
    """
    print("\n" + "=" * 60)
    print("[步骤 1/5] 生成 NL 风格 Prompts")
    print("=" * 60)
    
    # 解析路径
    source_dir = (script_dir / config["source_dir"]).resolve()
    prompts_dir = (script_dir / config["prompts_dir"]).resolve()
    
    print(f"📂 被测源码: {source_dir}")
    print(f"📤 输出目录: {prompts_dir}")
    
    # 检查源码目录
    if not source_dir.exists():
        raise FileNotFoundError(f"源码目录不存在: {source_dir}")
    
    # 调用 Prompt 生成器
    from modules.prompt_generator import PromptGenerator
    
    generator = PromptGenerator(
        source_dir=source_dir,
        output_dir=prompts_dir,
        language=config["language"],
        test_framework=config["test_framework"],
        min_complexity=config.get("min_complexity", 1),
        template_config=config["template_config"]
    )
    
    prompt_count = generator.generate_all()
    print(f"\n✅ 成功生成 {prompt_count} 个 prompts")
    
    return {
        "prompt_count": prompt_count,
        "prompts_dir": prompts_dir
    }


def step2_generate_tests(config: Dict[str, Any], script_dir: pathlib.Path, step1_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    步骤 2: 批量调用 LLM 生成测试用例，并提取代码
    
    输入：Prompt 目录
    输出：LLM 原始输出 + 提取后的测试代码
    返回：生成的测试文件数量和目录
    """
    print("\n" + "=" * 60)
    print("[步骤 2/5] 调用 LLM 生成测试用例")
    print("=" * 60)
    
    # 解析路径
    prompts_dir = (script_dir / config["prompts_dir"]).resolve()
    llm_output_dir = (script_dir / config["llm_output_dir"]).resolve()
    tests_dir = (script_dir / config["tests_dir"]).resolve()
    
    print(f"📂 Prompts 目录: {prompts_dir}")
    print(f"📤 LLM 输出: {llm_output_dir}")
    print(f"📤 测试代码: {tests_dir}")
    print(f"🤖 LLM 模型: {config['llm_model']}")
    
    # TODO: 实现 LLM 调用
    print("\n⏭️  待实现: modules.llm_caller")
    print("⏭️  待实现: modules.code_extractor")
    
    return {
        "test_count": 0,
        "tests_dir": tests_dir,
        "llm_output_dir": llm_output_dir
    }


def step3_run_tests(config: Dict[str, Any], script_dir: pathlib.Path, step2_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    步骤 3: 编译并运行测试用例
    
    输入：测试代码目录
    输出：编译结果 + JUnit XML 报告
    返回：测试运行统计信息
    """
    print("\n" + "=" * 60)
    print("[步骤 3/5] 编译并运行测试")
    print("=" * 60)
    
    # 解析路径
    tests_dir = (script_dir / config["tests_dir"]).resolve()
    source_dir = (script_dir / config["source_dir"]).resolve()
    output_dir = (script_dir / config["output_dir"]).resolve()
    reports_dir = (script_dir / config["reports_dir"]).resolve()
    
    print(f"📂 测试代码: {tests_dir}")
    print(f"📂 主源码: {source_dir}")
    print(f"📤 运行输出: {output_dir}")
    print(f"📊 报告目录: {reports_dir}")
    
    # TODO: 实现测试运行
    print("\n⏭️  待实现: modules.test_runner")
    
    return {
        "compiled_count": 0,
        "passed_count": 0,
        "failed_count": 0,
        "reports_dir": reports_dir
    }


def step4_collect_coverage(config: Dict[str, Any], script_dir: pathlib.Path, step3_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    步骤 4: 收集覆盖率信息
    
    输入：测试运行结果
    输出：JaCoCo 覆盖率报告（XML + HTML）
    返回：覆盖率统计信息
    """
    print("\n" + "=" * 60)
    print("[步骤 4/5] 收集覆盖率信息")
    print("=" * 60)
    
    # 解析路径
    coverage_dir = (script_dir / config["coverage_dir"]).resolve()
    jacoco_xml = (script_dir / config["jacoco_xml"]).resolve()
    jacoco_html = (script_dir / config["jacoco_html"]).resolve()
    
    print(f"📂 覆盖率目录: {coverage_dir}")
    print(f"📊 XML 报告: {jacoco_xml}")
    print(f"📊 HTML 报告: {jacoco_html}")
    
    # TODO: 实现覆盖率收集
    print("\n⏭️  待实现: modules.coverage_collector")
    
    return {
        "coverage_xml": jacoco_xml,
        "coverage_html": jacoco_html
    }


def step5_generate_report(config: Dict[str, Any], script_dir: pathlib.Path, 
                          step3_result: Dict[str, Any], step4_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    步骤 5: 生成统计报告
    
    输入：测试报告 + 覆盖率报告
    输出：汇总 CSV 文件
    返回：报告路径和统计信息
    """
    print("\n" + "=" * 60)
    print("[步骤 5/5] 生成统计报告")
    print("=" * 60)
    
    # 解析路径
    tests_dir = (script_dir / config["tests_dir"]).resolve()
    reports_dir = (script_dir / config["reports_dir"]).resolve()
    coverage_xml = (script_dir / config["coverage_xml"]).resolve()
    output_csv = (script_dir / config["output_csv"]).resolve()
    
    print(f"📂 测试代码: {tests_dir}")
    print(f"📂 JUnit 报告: {reports_dir}")
    print(f"📊 覆盖率 XML: {coverage_xml}")
    print(f"📤 输出 CSV: {output_csv}")
    
    # TODO: 实现报告生成
    print("\n⏭️  待实现: modules.report_generator")
    
    return {
        "csv_path": output_csv
    }


# ============================================================
# 主流程
# ============================================================

def main():
    """主入口：依次执行 5 个步骤"""
    script_dir = pathlib.Path(__file__).parent.resolve()
    
    print("=" * 60)
    print("🚀 LLM 测试用例生成工作流")
    print("=" * 60)
    
    try:
        # 步骤 1: 生成 Prompts
        result1 = step1_generate_prompts(STEP1_CONFIG, script_dir)

        return
        
        # 步骤 2: 生成测试代码
        result2 = step2_generate_tests(STEP2_CONFIG, script_dir, result1)
        
        # 步骤 3: 编译运行测试
        result3 = step3_run_tests(STEP3_CONFIG, script_dir, result2)
        
        # 步骤 4: 收集覆盖率
        result4 = step4_collect_coverage(STEP4_CONFIG, script_dir, result3)
        
        # 步骤 5: 生成报告
        result5 = step5_generate_report(STEP5_CONFIG, script_dir, result3, result4)
        
        # 输出总结
        print("\n" + "=" * 60)
        print("✅ 工作流完成！")
        print("=" * 60)
        print(f"📊 Prompts: {result1.get('prompt_count', 0)} 个")
        print(f"📊 测试用例: {result2.get('test_count', 0)} 个")
        print(f"📊 编译通过: {result3.get('compiled_count', 0)} 个")
        print(f"📊 测试通过: {result3.get('passed_count', 0)} 个")
        print(f"📊 最终报告: {result5.get('csv_path', 'N/A')}")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

