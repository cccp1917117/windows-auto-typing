# 模拟人工打字工具

这是一个仅支持 Windows 的可视化逐字输入工具，不使用剪贴板，也不需要安装第三方 Python 库。

## 启动

双击 `启动程序.bat`。

也可以在 PowerShell 中运行：

```powershell
& "C:\Users\Owner\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" "C:\Users\Owner\Documents\Codex\2026-07-18\ban\outputs\human_typing_app\app.py"
```

## 使用方法

1. 在大文本框中输入内容，或点击“打开文本文件”。
2. 根据需要调整字符间隔、单词间隔和倒计时。
3. 点击“开始输入”。
4. 在倒计时结束前点击 Word、网页或其他应用中的输入位置。
5. 如需停止，按 `Ctrl+Alt+Q`，或切回窗口点击“停止”。

默认字符间隔为 0.04–0.20 秒，单词间隔为 0.30–5.00 秒。
