# 参与开发

项目自己的代码采用 GPL-3.0-only；提交贡献时，请确保你有权按该许可提供这些修改。第三方文件继续保留自己的许可和来源，不要将它们重新标为本项目原创。

开发环境使用 64 位 Python 3.12。运行 `scripts/setup.ps1` 安装核心依赖。检查源码包无需下载模型或歌曲。依赖、缓存与临时目录放在项目的 `.venv/`、`tools/` 和 `.cache/` 中。

```powershell
. ./scripts/environment.ps1
node --check app/web/assets/app.js
.venv/Scripts/python.exe scripts/build_source_release.py --check
```

`npm run dev` 可启动热重载服务器；不需要安装 npm 依赖。请保持本地服务绑定回环地址。

修复问题时，描述触发条件、预期行为及验证结果。验证音频处理时可用代码生成短音调或静音，不要提交歌曲、歌词文件、模型权重、用户输出或未经授权的示例。格式模板来自 UtaFormatix。更改时请更新来源说明，并在目标软件中确认导入效果。

新增依赖或模型前核查代码和权重各自的许可、来源及校验方式。不能通过将下载交给用户来跳过授权核查。
