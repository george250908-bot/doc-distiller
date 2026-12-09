# DocDistiller 实测日志

执行日期：2026-12-06 UTC。环境：Python 3.12.3、pytest 9.2.0。命令：

```bash
DOC_DISTILLER_RUN_SMOKE=1 python3 -m pytest demos/github-public/smoke_tests demos/open-meteo/smoke_tests -v
```

| API / 接口 | 公开无 Key | 实测结果 | 失败归因 |
|---|---:|---|---|
| GitHub REST `GET /users/{username}`（`octocat`） | 是 | PASS，HTTP 200，响应 JSON 可解析 | 不适用 |
| GitHub REST `GET /repos/{owner}/{repo}`（`openai/openai-python`） | 是 | PASS，HTTP 200，响应 JSON 可解析 | 不适用 |
| Open-Meteo `GET /v1/forecast`（纬度/经度 0/0） | 是 | PASS，HTTP 200，响应 JSON 可解析 | 不适用 |

本次被选择的所有演示接口均成功；没有未解释的 API 端点失败。GitHub API 的其它未纳入演示操作没有实测。所有测试只做 GET 只读请求，不代表完整服务健康度，也不验证速率限制或长期稳定性。

来源：GitHub 官方文档说明 REST API 有公开 OpenAPI 描述；规范文件使用 `github/rest-api-description` 的 `descriptions/api.github.com/api.github.com.json`。Open-Meteo 接口/参数来自官方 forecast 文档页，官方页面说明 `apikey` 仅商业保留资源需要。对应链接见 README 与设计文档。
