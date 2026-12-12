# 发布 mingli-mcp

## 准备版本

在仓库根目录使用 Python 3.10 以上的虚拟环境。更新 `mingli_mcp/__init__.py` 中的 `__version__`、`server.json`、`package.json` 和 `package-lock.json`，同步变更记录。确认发行版本高于已发布版本，提交源码后执行下列命令。

```bash
python -m pip install -e '.[dev]' build twine
python -m pytest -q
bash scripts/check_ready_to_publish.sh --build dist
```

脚本默认使用 `python3`，可用 `PYTHON` 指定解释器。隔离环境默认使用 pip，已安装 uv 时可设置 `BUILD_INSTALLER=uv`。省略 `--build dist` 只做预检。构建时使用 `git archive` 导出当前提交，在临时目录产生 wheel 和源码包，执行 Twine 检查，再比对两个包里的模块和 Git 文件清单。成功后才会创建输出目录。已有 dist 时请指定新目录，并在后续命令中使用相同路径。

GitHub Actions 的 CI 构建也使用这一脚本。可以直接下载对应提交的 `dist-packages`，解压到新的 dist 目录。不要混用不同提交或不同版本的文件。

## 验证安装

在仓库之外的干净环境中验证，避免误用本地可编辑安装。

```bash
check_dir=$(mktemp -d)
python -m venv "$check_dir/venv"
"$check_dir/venv/bin/python" -m pip install dist/*.whl
PYTHON="$check_dir/venv/bin/python" bash scripts/tests/test_mcp_handshake.sh
```

## 上传

预检和 CI 都不会上传。确认提交、版本和产物后，使用本地凭据管理器提供 PyPI 发布凭据。不要把令牌写进仓库。使用 TestPyPI 时单独配置该环境的凭据。

```bash
# 可选的测试发布
python -m twine upload --repository testpypi dist/*.whl dist/*.tar.gz

# 正式发布
python -m twine upload dist/*.whl dist/*.tar.gz
```

若上传中断，先核对 PyPI 上该版本的文件名和 SHA256，只补传缺少的文件。发布后在干净环境按版本安装，验证命令行和 MCP 的 `initialize`、`tools/list`，再核对托管服务的工具目录。

## 常见问题

- 版本不一致时，核对 Python 包、MCP 清单、npm 清单及锁文件根节点。破坏兼容性的修改增加主版本号，兼容的新功能增加次版本号，修复增加修订号。
- 文件清单不一致时，检查 `MANIFEST.in`、`pyproject.toml` 和 `git ls-files mingli_mcp`。本地忽略目录 `mingli_mcp/systems/bazi/lib` 不应进入任何分发包。
- 上传返回 403 时，检查上传目标、令牌所属环境与项目权限。请勿在工单或日志中粘贴凭据。

## 参考资源

- [Python Packaging User Guide](https://packaging.python.org/)
- [PyPI Help](https://pypi.org/help/)
- [Twine Documentation](https://twine.readthedocs.io/)
- [PEP 517](https://peps.python.org/pep-0517/)
