# DocDistiller 设计文档

## 目标与处理顺序

DocDistiller 接受官方文档站点、`llms.txt` 或 OpenAPI JSON 地址。发现顺序是：先检查站点根目录的 `llms.txt` 并尝试其中指向的 OpenAPI JSON；然后检查直接给定 URL 和常见 OpenAPI JSON 地址；最后把输入当作文档索引页，抽取指向 `.json` / `.yaml` 的链接。当前稳定解析目标为 JSON OpenAPI 3.x / Swagger 2.x。已生成包记录实际来源和发现路径，避免来源丢失。

OpenAPI 路径项展开为 operation。参数合并路径级与操作级参数，记录 path/query/header 等位置、required 标记、基础类型与说明。认证要求来自 operation `security`，未覆盖时回退到文档级 `security`，再按 security scheme 名称和类型注明。参数 `$ref` 和 JSON Schema `$ref` 暂时不解引用；这些参数会被略过，避免错误地猜测类型。OpenAPI 3 requestBody 被简化成一个 `body` 参数。

输出包含机器可读 `interfaces.json`、Python `client.py`、每个 operation 一条 opt-in pytest 文件，以及 `README.md`。客户端只提供传输层 JSON 请求能力，不自动重试、不推断分页、不执行有副作用的写请求。生成 smoke test 默认跳过；必须显式设置 `DOC_DISTILLER_RUN_SMOKE=1` 才发出网络请求。

## 文档差异和降级

文档 HTML 并非统一的接口格式。工具优先寻找结构化规范，避免从自由文本猜测参数必填性和响应结构。如果索引页只链接规范，可跟随 JSON/YAML 文件链接。当前实现只解析 JSON；YAML 会明确报错并建议提供 JSON，不会静默输出空包。没有机器可读规范的纯 HTML 文档不能可靠地自动恢复完整接口集合，因此当前拒绝将页面文本冒充结构化接口清单。Open-Meteo 演示把官方页面列出的 forecast 参数表转换成极小的规范化输入；这是展示从官方参考页归一化后的输出，不声称 CLI 已具备通用 HTML 表格语义解析。

参数 `$ref` 未解析时会略过该参数；复杂 `oneOf`、`anyOf`、`allOf`、嵌套 schema、回调、webhook、multipart 上传、cookie auth、OAuth 流程和响应模型暂不生成强类型对象。类型映射仅覆盖常见标量及 list/dict 基础类型，无法从缺失或复杂 schema 推断安全类型时使用 `Any`。path 参数通过 URL 编码插入；query 值交给标准库编码。客户端对认证只支持 Bearer token 简化注入；其他认证方式仅在清单中披露，不声称可自动配置。

## 为什么这样取舍

高质量机器可读规范比猜测式网页抓取更适合自动化生成。错误生成一个“看似可用”的必填参数或认证配置比明确报出覆盖边界更危险。初版先保证发现路径透明、接口元数据可追溯、请求能被人工检查，并将 live smoke 限定为用户明确启用的操作。每个测试是独立文件，可单项重跑；演示只选择公开、只读端点，避免批量触发写入和认证风险。

## 演示覆盖边界

GitHub 演示从 GitHub 官方完整 OpenAPI 文件中裁切两个只读公共操作：`GET /users/{username}` 与 `GET /repos/{owner}/{repo}`，而不是声称跑通整个 GitHub API。完整 GitHub API 含受权限保护、写入或需具体业务输入的操作，不适合无凭据全量调用。Open-Meteo 演示覆盖官方页面描述的 `GET /v1/forecast`。每个演示包中的接口均对应一条生成 smoke test，并逐个执行；非公开、需要 Key 的接口如未选入演示，只生成封装、不实测，并在接口清单记录鉴权要求。
