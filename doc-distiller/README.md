# DocDistiller

DocDistiller 将 API 文档蒸馏为接口清单、带类型注解的 Python HTTP 客户端、每接口一条冒烟测试和 Markdown 说明。

## 安装 / 使用

Python 3.10+，仅使用标准库即可运行 CLI：

```bash
python -m docdistiller.cli https://api.example.com -o generated
```

也可直接输入 `llms.txt` 或 OpenAPI JSON 地址。生成测试需安装 `pytest`，且默认跳过网络请求；设置 `DOC_DISTILLER_RUN_SMOKE=1` 才执行。若接口需鉴权，传入 `API_TOKEN` 环境变量。当前支持 OpenAPI JSON / Swagger JSON；见 [设计文档](DESIGN.md) 了解边界。

## 演示与验证

`demos/github-public` 和 `demos/open-meteo` 各包含接口清单、客户端和独立 smoke test。`logs/` 保存生成和实测记录。重跑演示：

```bash
python build_demos.py
DOC_DISTILLER_RUN_SMOKE=1 python -m pytest demos/github-public/smoke_tests demos/open-meteo/smoke_tests -v
```

## License

MIT，见 [LICENSE](LICENSE)。
