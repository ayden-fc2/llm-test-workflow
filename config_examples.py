#!/usr/bin/env python3
# coding: utf-8

"""
配置示例：不同语言和测试框架的配置模板

使用方式：复制对应的配置到 run.py 的 CONFIG 字典中
"""

# ==================== Java + JUnit 配置 ====================
JAVA_JUNIT_CONFIG = {
    "STEP1_CONFIG": {
        "source_dir": "./input/defects4j/workspace/output/buggy/Chart/1/source",  # 被测源码目录
        "prompts_dir": "./input/defects4j/workspace/output/prompts/buggy/Chart/1/source",             # Prompt 输出目录
        "language": "java",                                # 编程语言
        "test_framework": "junit",                         # 测试框架
        
        # 方法过滤条件
        "min_complexity": 10,                               # 最小圈复杂度
        
        # Prompt 模板配置
        "template_config": {
            "coverage_target": 90,
            "include_boundary_values": True,
            "include_edge_cases": True,
        }
    }
}

# ==================== C++ + Google Test 配置 ====================
CPP_GTEST_CONFIG = {
    "STEP1_CONFIG": {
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
}

# ==================== Python + pytest 配置 ====================
PYTHON_PYTEST_CONFIG = {
    "source_dir": "./src",
    "language": "python",
    "test_framework": "pytest",
    "output_root": "./output",
    "prompts_dir": "./output/prompts/nl",
    "tests_dir": "./output/tests",
    "reports_dir": "./output/reports",
    "csv_path": "./output/summary.csv",
    
    # pytest 命令（无需编译）
    "build_cmd": "echo 'Python 无需编译'",
    "build_test_cmd": "echo 'Python 测试无需编译'",
    "run_test_cmd": "pytest {tests_dir} --junitxml={reports_dir}/results.xml --cov={source_dir} --cov-report=html:{reports_dir}/coverage",
    
    "template_config": {
        "coverage_target": 90,
        "include_boundary_values": True,
        "include_edge_cases": True,
    }
}

# ==================== Go + testing 配置 ====================
GO_TESTING_CONFIG = {
    "source_dir": "./",
    "language": "go",
    "test_framework": "testing",
    "output_root": "./output",
    "prompts_dir": "./output/prompts/nl",
    "tests_dir": "./output/tests",
    "reports_dir": "./output/reports",
    "csv_path": "./output/summary.csv",
    
    # Go test 命令
    "build_cmd": "go build ./...",
    "build_test_cmd": "echo 'Go 测试无需单独编译'",
    "run_test_cmd": "go test -v -coverprofile={reports_dir}/coverage.out ./... | tee {reports_dir}/test.log",
    
    "template_config": {
        "coverage_target": 90,
        "include_boundary_values": True,
        "include_edge_cases": True,
    }
}

