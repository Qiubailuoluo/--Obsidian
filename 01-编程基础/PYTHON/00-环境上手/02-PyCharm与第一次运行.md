> 上一篇：[[01-安装Python]]  
> 本篇：用 PyCharm 新建项目，跑通 `print`。

# 1. 安装与选解释器

- 下载 **PyCharm Community**（免费）。  
- New Project → **Interpreter**：选本机 Python，或让它新建虚拟环境（推荐）。

```mermaid
flowchart LR
  you[你写 hello.py] --> idea[PyCharm]
  idea --> py[本机 / .venv 里的 python]
  py --> out[控制台输出 hello]
```

PyCharm 只是壳；真正跑代码的仍是解释器。

# 2. 最小程序

新建 `hello.py`：

```python
# 单行注释：说明为什么，不要复述代码
print("hello")
```

| 做法 | 描述 |
|------|------|
| PyCharm | 右键 → Run，或点绿色三角 |
| 终端 | `python hello.py` |

出现 `hello` 即过关。

# 3. 注释

| 写法 | 描述 |
|------|------|
| `# …` | 单行 |
| 行尾 `# …` | 跟在语句后面 |

# 4. 易错

| 现象 | 处置 |
|------|------|
| 找不到 `python` | 重装勾选 PATH，或用 `py`；重开终端 |
| No interpreter | Settings → Project → Python Interpreter |
| 版本不对 | 看右下角路径；`where python` |

# 5. 小结

- PyCharm + 解释器，跑通 `hello.py`。  
- 下一章开始语法。

下一章：[[../01-基础语法/00-总览]]  
返回：[[00-总览]]
