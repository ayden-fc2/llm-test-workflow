#!/usr/bin/env python3
# coding: utf-8

"""
NL 风格 Prompt 生成器

功能：
- 扫描 Java 源码目录
- 为每个可测试方法生成 NL 风格的提示词
- 支持自定义模板配置

依赖：
    pip install javalang
"""

import os
import pathlib
import shutil
from typing import Dict, List, Optional
import javalang


class PromptGenerator:
    """NL 风格测试用例 Prompt 生成器（支持多语言）"""
    
    # 简化的通用 NL 模板
    DEFAULT_TEMPLATE = """请为以下代码生成高质量的单元测试用例。

## 目标代码
**语言**: {language}
**文件**: {file_path}
**包/命名空间**: {package}
**类/结构**: {class_name}
**方法/函数**: {method_name}
**签名**: {method_signature}
**圈复杂度**: {complexity}

## 代码片段
```{language}
{method_snippet}
```

## 测试要求
1. **测试框架**: {test_framework}
2. **覆盖率目标**: 语句覆盖 ≥{coverage_target}%，分支覆盖 ≥{coverage_target}%
3. **边界值测试**: 包含零值、负值、最大/最小值、空值、特殊值等边界情况
4. **异常测试**: 覆盖所有可能的异常路径和错误处理分支
5. **独立性**: 每个测试用例独立运行，不依赖执行顺序

## 输出要求
- 仅输出完整的测试代码（包含必要的 import/include）
- 确保代码可编译运行
- 测试命名清晰，反映测试意图
- 使用测试框架的标准断言方法
"""
    
    def __init__(
        self,
        source_dir: pathlib.Path,
        output_dir: pathlib.Path,
        language: str = "java",
        test_framework: str = "junit",
        min_complexity: int = 1,
        template_config: Optional[Dict] = None
    ):
        self.source_dir = source_dir
        self.output_dir = output_dir
        self.language = language.lower()
        self.test_framework = test_framework
        self.min_complexity = min_complexity
        self.template_config = template_config or {}
        
        # 确保输出目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_all(self) -> int:
        """扫描源码目录并生成所有 prompts，返回生成数量"""
        # 清空输出目录
        if self.output_dir.exists():
            print(f"🗑️  清空输出目录: {self.output_dir}")
            shutil.rmtree(self.output_dir)
        
        # 重新创建输出目录
        self.output_dir.mkdir(parents=True, exist_ok=True)
        print(f"📁 创建输出目录: {self.output_dir}")
        
        count = 0
        for java_file in self._scan_java_files():
            try:
                prompts = self._generate_prompts_for_file(java_file)
                count += len(prompts)
            except Exception as e:
                print(f"⚠️  跳过文件 {java_file}: {e}")
        return count
    
    def _scan_java_files(self) -> List[pathlib.Path]:
        """扫描所有源文件（根据语言类型，排除测试目录）"""
        # 根据语言确定文件扩展名
        extensions = {
            "java": [".java"],
            "cpp": [".cpp", ".cc", ".cxx", ".c"],
            "python": [".py"],
            "go": [".go"],
            "rust": [".rs"],
        }
        exts = extensions.get(self.language, [".java"])
        
        source_files = []
        for root, _, files in os.walk(self.source_dir):
            # 跳过测试目录
            root_normalized = root.replace("\\", "/")
            if any(test_dir in root_normalized for test_dir in ["/test", "/tests", "/__test__", "/__tests__"]):
                continue
            
            for filename in files:
                if any(filename.endswith(ext) for ext in exts):
                    source_files.append(pathlib.Path(root) / filename)
        
        return source_files
    
    def _generate_prompts_for_file(self, source_file: pathlib.Path) -> List[pathlib.Path]:
        """为单个源文件生成所有方法/函数的 prompts"""
        # 目前仅支持 Java，未来可扩展其他语言
        if self.language == "java":
            return self._generate_prompts_for_java(source_file)
        elif self.language == "cpp":
            # TODO: 实现 C++ 解析
            raise NotImplementedError(f"暂不支持 {self.language} 语言")
        elif self.language == "python":
            # TODO: 实现 Python 解析
            raise NotImplementedError(f"暂不支持 {self.language} 语言")
        else:
            raise ValueError(f"未知语言: {self.language}")
    
    def _generate_prompts_for_java(self, java_file: pathlib.Path) -> List[pathlib.Path]:
        """为 Java 文件生成所有方法的 prompts"""
        src_text = self._read_text(java_file)
        
        # 解析 Java AST
        try:
            tree = javalang.parse.parse(src_text)
        except Exception as e:
            raise RuntimeError(f"无法解析 Java 文件: {e}")
        
        package = getattr(tree.package, "name", "") if tree.package else ""
        imports = self._collect_imports(tree)
        
        generated = []
        for type_decl in tree.types or []:
            if not isinstance(type_decl, javalang.tree.ClassDeclaration):
                continue
            
            for method in type_decl.methods or []:
                if not isinstance(method, javalang.tree.MethodDeclaration):
                    continue
                
                # 计算圈复杂度
                complexity = self._calculate_cyclomatic_complexity(method)
                
                # 过滤：只为满足阈值的方法生成 prompt
                if complexity < self.min_complexity:
                    print(f"  ⏭️  跳过 {type_decl.name}.{method.name} (复杂度: {complexity})")
                    continue
                
                # 生成单个方法的 prompt
                prompt_path = self._generate_method_prompt(
                    java_file, src_text, package, imports, type_decl, method, complexity
                )
                generated.append(prompt_path)
                print(f"  ✓ {prompt_path.name} (复杂度: {complexity})")
        
        return generated
    
    def _generate_method_prompt(
        self,
        java_file: pathlib.Path,
        src_text: str,
        package: str,
        imports: List[str],
        class_decl,
        method_decl,
        complexity: int
    ) -> pathlib.Path:
        """为单个方法生成 NL prompt"""
        
        # 提取方法信息
        method_sig = self._build_method_signature(class_decl, method_decl)
        throws = self._get_throws_list(method_decl)
        snippet = self._extract_method_snippet(src_text, method_decl)
        float_hint = self._infer_float_hint(method_decl.return_type)
        
        # 计算相对路径
        try:
            rel_path = java_file.relative_to(self.source_dir)
        except ValueError:
            rel_path = java_file.name
        
        # 填充模板
        prompt = self.DEFAULT_TEMPLATE.format(
            language=self.language,
            test_framework=self.test_framework,
            file_path=str(rel_path),
            package=package or "(default)",
            class_name=class_decl.name,
            method_name=method_decl.name,
            method_signature=method_sig,
            method_snippet=snippet,
            complexity=complexity,
            coverage_target=self.template_config.get("coverage_target", 90)
        )
        
        # 写入文件
        safe_name = f"{(package or 'default').replace('.', '_')}.{class_decl.name}.{method_decl.name}.txt"
        output_path = self.output_dir / safe_name
        self._write_text(output_path, prompt)
        
        return output_path
    
    # ==================== 辅助方法 ====================
    
    @staticmethod
    def _read_text(path: pathlib.Path) -> str:
        """读取文本文件"""
        with path.open("r", encoding="utf-8") as f:
            return f.read()
    
    @staticmethod
    def _write_text(path: pathlib.Path, text: str) -> None:
        """写入文本文件"""
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            f.write(text)
    
    @staticmethod
    def _collect_imports(tree) -> List[str]:
        """收集 import 语句"""
        try:
            imports = []
            for imp in tree.imports or []:
                path = getattr(imp, "path", None)
                if path:
                    imports.append(f"import {path};")
            return imports
        except Exception:
            return []
    
    @staticmethod
    def _type_to_str(type_obj) -> str:
        """将 AST 类型对象转为字符串"""
        if type_obj is None:
            return "void"
        if isinstance(type_obj, str):
            return type_obj
        
        try:
            name = type_obj.name
        except Exception:
            return str(type_obj)
        
        # 处理数组维度
        if getattr(type_obj, "dimensions", 0):
            name += "[]" * len(type_obj.dimensions)
        
        return name
    
    def _build_method_signature(self, class_decl, method_decl) -> str:
        """构建方法签名字符串"""
        params = []
        for param in method_decl.parameters:
            param_type = self._type_to_str(param.type)
            params.append(f"{param_type} {param.name}")
        
        return_type = self._type_to_str(method_decl.return_type)
        modifiers = " ".join(sorted(method_decl.modifiers)) if method_decl.modifiers else ""
        
        sig = f"{modifiers} {return_type} {class_decl.name}.{method_decl.name}({', '.join(params)})"
        return sig.strip()
    
    @staticmethod
    def _get_throws_list(method_decl) -> str:
        """获取异常列表"""
        if not getattr(method_decl, "throws", None):
            return "无"
        return ", ".join(getattr(ex, "name", str(ex)) for ex in method_decl.throws)
    
    @staticmethod
    def _extract_method_snippet(src_text: str, method_decl) -> str:
        """提取方法体代码片段（完整方法体，不限制行数）"""
        lines = src_text.splitlines()
        start_line = getattr(method_decl, "position", None)
        if not start_line:
            return "// 无法定位方法体"
        
        start_idx = start_line.line - 1
        
        # 找到方法体起始的 '{'
        i = start_idx
        while i < len(lines) and "{" not in lines[i]:
            i += 1
        
        if i >= len(lines):
            return "\n".join(lines[start_idx:start_idx + 10])
        
        # 基于大括号配对截取方法体
        snippet = []
        brace_count = 0
        started = False
        
        for j in range(i, len(lines)):
            line = lines[j]
            snippet.append(line)
            brace_count += line.count("{")
            brace_count -= line.count("}")
            
            if not started and "{" in line:
                started = True
            
            if started and brace_count == 0:
                break
        
        # 返回完整方法体
        return "\n".join(snippet)
    
    def _infer_float_hint(self, return_type) -> str:
        """推断浮点数断言提示"""
        type_str = self._type_to_str(return_type).lower()
        if any(keyword in type_str for keyword in ["double", "float", "number", "bigdecimal"]):
            return "可能涉及浮点/数值；断言使用 delta（例如 1e-9）"
        return "常规精确断言即可"
    
    def _calculate_cyclomatic_complexity(self, method_decl) -> int:
        """
        计算方法的圈复杂度
        圈复杂度 = 决策点数量 + 1
        决策点包括：if, for, while, do, case, catch, &&, ||, ?:
        """
        complexity = 1  # 基础复杂度
        
        def count_nodes(node):
            """递归遍历 AST 节点统计决策点"""
            nonlocal complexity
            
            if node is None:
                return
            
            # 如果是基本类型，直接返回
            if isinstance(node, (str, int, float, bool)):
                return
            
            # 控制流语句
            if isinstance(node, (javalang.tree.IfStatement, 
                                javalang.tree.ForStatement,
                                javalang.tree.WhileStatement,
                                javalang.tree.DoStatement,
                                javalang.tree.SwitchStatementCase,
                                javalang.tree.CatchClause)):
                complexity += 1
            
            # 逻辑运算符（&&, ||）
            elif isinstance(node, javalang.tree.BinaryOperation):
                if hasattr(node, 'operator') and node.operator in ['&&', '||']:
                    complexity += 1
            
            # 三元运算符
            elif isinstance(node, javalang.tree.TernaryExpression):
                complexity += 1
            
            # 递归遍历子节点
            if hasattr(node, 'children'):
                try:
                    children = node.children
                    if isinstance(children, (list, tuple, set)):
                        for child in children:
                            count_nodes(child)
                    elif children is not None:
                        count_nodes(children)
                except (AttributeError, TypeError):
                    # 某些节点可能没有有效的 children 或无法迭代
                    pass
        
        # 遍历方法体
        if hasattr(method_decl, 'body') and method_decl.body:
            if isinstance(method_decl.body, (list, tuple, set)):
                for statement in method_decl.body:
                    count_nodes(statement)
            else:
                count_nodes(method_decl.body)
        
        return complexity
    

