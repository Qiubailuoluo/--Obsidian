> 上一篇：[[00-总览]]  
> 本篇：装好 Python，终端里能看到版本。

# 1. 要装什么

| 名字 | 描述 |
|------|------|
| Python（解释器） | 读取 `.py` 并执行。安装包里通常带 `pip`（装第三方库） |
| `python` / `py` | 终端里启动解释器的命令 |

本库叙述锚点：**Python 3.11 或 3.12**（不要装成 2.x）。

```mermaid
flowchart TB
  subgraph py [本机 Python]
    interp[解释器 python]
    pip[pip 包管理]
    stdlib[标准库]
  end
  file[.py 源码] --> interp
  pip --> third[第三方库 如 requests]
  interp --> stdlib
  interp --> third
```

和 Java 对照（只建直觉，不必背）：

| Java | Python |
|------|--------|
| JDK = javac + java + 类库 | 解释器直接跑源码 + 标准库 + pip |
| `JAVA_HOME` / PATH | 安装时勾选 PATH |
| IDEA 选 SDK | PyCharm 选 Interpreter |

# 2. 安装（Windows）

1. 打开 [python.org](https://www.python.org/downloads/) 下载 Windows 安装包。  
2. 勾选 **Add python.exe to PATH**。  
3. 装完后**新开** PowerShell / CMD。

```text
python --version
pip --version
```

都能打出版本即可。若只有 `py --version`，可用 `py` 代替 `python`。

Linux / macOS：常用 `python3 --version`。

# 3. 多版本时谁说了算

终端找命令时，PATH 里**靠前**的生效。PyCharm 里再单独指定项目解释器，避免「终端一个版本、IDE 另一个」。

项目隔离用 **虚拟环境** `.venv`，见 [[../03-模块与工程组织/00-总览]]。本篇先保证本机有一份能跑的 Python。

# 4. 小结

- 装 3.11/3.12，PATH 通，`python --version` 有输出。  
- 下一篇用 PyCharm 跑第一行字。

下一篇：[[02-PyCharm与第一次运行]]  
返回：[[00-总览]]
