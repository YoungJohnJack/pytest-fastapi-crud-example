# AI Coding Skill 改造与受控开发实践说明文档

> **提交清单**：
> - 定制 Skill 文件：`pytest-fastapi-crud-example/.agents/skills/fastapi-safe-change/SKILL.md`
> - 第三方开源许可保留：`pytest-fastapi-crud-example/.agents/skills/fastapi-safe-change/LICENSE-THIRD-PARTY.txt`
> - 使用工具：Antigravity（兼容标准 `.agents/skills/<name>/SKILL.md` 规范）

---

## 一、开发任务与完成标准

### 1.1 任务背景与选择
本实践选取开源轻量级后端项目 **[Pytest-with-Eric/pytest-fastapi-crud-example](https://github.com/Pytest-with-Eric/pytest-fastapi-crud-example)**（Python 3.12 + FastAPI + SQLAlchemy 2.0 + SQLite + Pytest）作为改造对象。项目原有 8 个 CRUD 单元测试（`pytest -v` 基线全部通过），结构清晰，便于验证改动范围与回归影响。

通过走读源码发现，项目中的用户列表接口 `GET /api/users/`（位于 `app/user.py`）存在四处明显缺口：缺少单元测试覆盖、不支持按激活状态 `activated` 筛选、分页参数 `page`/`limit` 缺少边界校验、缺少固定排序且 `search` 仅匹配 `first_name`。因此，本次确定一个边界明确的小型开发任务：**完善 `GET /api/users/` 用户列表接口并补齐单元测试**。

### 1.2 完成标准
任务完成后需同时满足以下 7 条可验证标准：
1. **向后兼容**：不传查询参数调用 `GET /api/users/` 返回 `200`，响应结构保持 `{status, results, users}` 不变，`results` 仍为当前页条数。
2. **状态筛选**：新增可选查询参数 `activated: bool | None`，传 `true`/`false` 仅返回对应状态用户，非法值返回 `422`。
3. **分页与参数校验**：`page >= 1`（默认 1）、`1 <= limit <= 100`（默认 10）、`search` 最大长度 100，任意越界或非法类型输入返回 `422`。
4. **搜索与排序规则**：`search` 先去首尾空格（空串视为不筛选），不区分大小写地匹配 `first_name` 或 `last_name`，且对 `%`/`_` 按字面字符处理；结果按 `createdAt DESC, id ASC` 稳定排序，分页结果不重不漏。
5. **组合筛选**：`search` 与 `activated` 可组合生效，无匹配时返回 `results=0` 且 `users=[]`。
6. **原有功能不受影响**：原有 8 个基线 `pytest` 用例及全部新增用例在随机执行顺序（`pytest-randomly`）下均通过。
7. **改动范围严格受控**：`git diff --stat` 仅包含 `app/user.py` 和 `tests/test_crud_api.py`，不改动数据模型、数据库连接、入口配置与依赖文件。

---

## 二、参考 Skill 及改造原因

### 2.1 参考来源与许可说明
- **参考 Skill**：`verification-before-completion`
- **来源仓库**：[obra/superpowers](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md)（作者：Jesse Vincent）
- **许可协议**：**MIT License**（Copyright (c) 2025 Jesse Vincent）。已在定制 Skill 的 `SKILL.md` 头部注明改编来源，并在同目录保留完整原始许可文件 `LICENSE-THIRD-PARTY.txt`。
- **主要用途**：建立“没有新鲜验证证据绝不宣称完成”的收尾闸门，强制 AI 在宣称修复或通过前必须实际运行验证命令、读取完整输出与退出码，并列出“应该没问题”“似乎通过”等红线警示语。

### 2.2 为何不能直接满足本任务
原 Skill 聚焦于通用场景下的“收尾验证”，直接用于本次 FastAPI 增量开发任务存在四点不足：
1. **缺少改前确认环节**：原 Skill 不要求 AI 在动代码前先对齐需求与拟修改文件，遇到模糊需求（如 `search` 匹配哪些字段、分页上限、排序策略）时，AI 容易自行猜测并直接改动代码。
2. **缺少仓库级范围红线**：原 Skill 未限定允许修改的目录与文件边界，AI 可能在开发列表接口时顺手重构其他接口或改动 `tests/conftest.py`、`app/schemas.py` 等无关文件，扩大回归风险。
3. **未绑定项目验证环境**：未指定本项目的虚拟环境测试命令（`.\.venv\Scripts\pytest.exe -v`），也未针对项目自带的 `pytest-randomly` 插件要求检查测试顺序稳定性。
4. **缺少结构化诚实披露模板**：未强制要求 AI 将未实际运行的检查项显式标为 `[未验证]` 并说明原因，也未要求主动列出需人工复核的风险点。

---

## 三、个性化改造规则与使用方法

### 3.1 具体改造内容及任务适配
改造后的 Skill 命名为 **`fastapi-safe-change`**，在保留原 Skill“铁律 + 红线警示”核心思想的基础上，构建了四阶段受控工作流：

| 改造维度 | 新增/强化规则 | 如何适配本次任务 |
| :--- | :--- | :--- |
| **范围红线（Scope Guard）** | 仅允许改动 `app/user.py`、`tests/test_crud_api.py`（`app/schemas.py` 需确认）；禁止修改 `models.py`/`database.py`/`main.py`/`conftest.py`/依赖配置及其他路由；发现范围外隐患**只记录不修改**。 | 防止 AI 越界改动数据库结构或其他 CRUD 接口，确保 `git diff` 聚焦且便于审查。 |
| **改前确认闸门（Phase 1）** | 读完相关代码后必须**暂停**，输出「需求理解 + 待确认问题 + 拟修改文件清单 + 验收标准」，等待用户明确回复后才允许编辑文件；严禁猜测模糊需求。 | 将 `search` 匹配字段、大小写、首尾空格、长度上限、`limit` 上限与排序规则前置澄清，避免返工。 |
| **最小化实现（Phase 2）** | 优先使用 FastAPI 原生 `Query(...)` 参数校验，保持默认参数与响应结构向后兼容，新增测试覆盖正常/组合/边界/422 场景。 | 避免手写冗余校验逻辑，保证原有 8 个基线测试零改动兼容。 |
| **项目实操验证（Phase 3）** | 最终编辑后必须依次运行 `.\.venv\Scripts\pytest.exe -v`、`git status --short`、`git diff --stat` 与 `git diff`，核对退出码与完整输出。 | 绑定真实本地环境与 Git 范围核验，兼顾 `pytest-randomly` 随机顺序检查。 |
| **证据化交付（Phase 4）** | 强制按 5 段模板汇报：改动摘要、实跑命令与输出、验收逐条核对、显式标注 `[未验证]` 的未运行项及原因、建议人工复核重点。 | 杜绝口头“已完成/测试通过”，把已验证证据与未覆盖盲区明确区分。 |

### 3.2 在 Antigravity 中的使用方法
1. 将改造后的 Skill 放置在项目根目录的 `.agents/skills/fastapi-safe-change/SKILL.md`（同目录附 `LICENSE-THIRD-PARTY.txt`）。
2. 在 Antigravity 中打开项目目录 `pytest-fastapi-crud-example` 作为 Workspace，系统按项目级规范自动发现该 Skill。
3. 新建干净对话并在提示词中指定使用 `fastapi-safe-change` 执行任务：第一轮审核 AI 输出的确认方案并逐条回答待确认问题；第二轮放行代码修改并收取 5 段式证据交付报告，再进行人工抽检。

---

## 四、实际试用过程、改动内容与检查结果

### 4.1 关键交互表现（详见附录 A）
为检验 Skill 是否真正拦截猜测行为，第一轮提示词刻意未写明 `search` 匹配字段、大小写规则与 `limit` 上限。试用过程中可清晰观察到两处关键行为：
- **第一轮（确认闸门生效）**：AI 读完 Skill 与代码后明确停止在修改之前（零文件改动），一次性列出 6 个待确认问题（包括主动识别出原接口缺少 `ORDER BY` 导致分页顺序不固定、`search` 去空与 `max_length` 边界），列出精确到函数级的拟修改清单与 9 条验收标准，同时发现 `conftest.py` 存在测试数据未回滚隔离风险但严守红线未越界修改（见附录 A 图 1–3）。
- **第二轮（受控实施与证据交付）**：人工逐条确认 6 个问题后，AI 执行最小化修改、运行验证命令并按 5 段式模板交付完整报告（见附录 A 图 4–8）。

### 4.2 实际代码变更（详见附录 B）
通过 `git diff --stat` 核实，本次仅修改 2 个文件，共 `+224 / -4` 行：
- **`app/user.py`（+26 / -4 行）**：仅改动 `get_users` 及必要导入（`func`、`or_`、`Query`）。为 `limit`、`page`、`search`、`activated` 添加 `Query(...)` 校验；对 `search` 执行 `strip().lower()` 后使用 `func.lower(...)` + `contains(..., autoescape=True)` 匹配 `first_name` 或 `last_name`；增加 `activated` 过滤与 `order_by(createdAt.desc(), id.asc())`。其余 4 个接口未动。
- **`tests/test_crud_api.py`（+202 行）**：原有 8 个基线用例零改动；在文件末尾新增 4 个辅助函数（使用唯一随机前缀规避测试库残留干扰）和 13 个测试函数（参数化展开共 25 个新用例），覆盖默认响应、单/双字段搜索、大小写、去空、空搜索、通配符转义、`activated` 单独与组合筛选、分页、合法边界与 9 组 `422` 非法参数。

### 4.3 实际执行的检查与结果（详见附录 C）

| 检查项 | 执行方式与命令 | 结果（退出码） | 说明 |
| :--- | :--- | :--- | :--- |
| **全量自动化测试（AI 试用运行）** | `.\.venv\Scripts\pytest.exe -v`（随机种子 `1248615595`）及另 2 种顺序（`--randomly-seed=1`、`-p no:randomly`） | **33 passed**（退出码 `0`） | 含原有 8 个基线用例与 25 个新增用例；AI 在修复测试文件末尾换行格式后重新运行确认。 |
| **全量自动化测试（人工独立复现）** | 本地独立重跑 `.\.venv\Scripts\pytest.exe -v`（随机种子 `1717635860`） | **33 passed in 1.28s**（退出码 `0`） | 独立复现验证全部通过，无随机顺序失败（原始输出见附录 C）。 |
| **改动范围核验** | `git status --short` / `git diff --stat` / `git diff` | 仅 `app/user.py` 与 `tests/test_crud_api.py`（退出码 `0`） | 受保护文件零改动，无调试残留（仅 `.agents/` 为新增 Skill 目录）。 |
| **真实 HTTP 联调、静态检查与性能测试** | 未运行 `uvicorn`、`ruff`/`mypy`、非 SQLite 数据库测试及压测 | **`[未验证]`** | 仅使用 `TestClient` 内存调用；项目未配置 linter/typecheck 与多库压测环境。 |

---

## 五、结果可信度评估：已有证据支持 vs 仍需人工复核

### 5.1 已有充分证据支持的结果
1. **改动边界可信**：独立执行 `git status` 与 `git diff` 证明修改严格落在 `app/user.py` 的 `get_users` 和 `tests/test_crud_api.py` 末尾，受保护文件及其他接口未受触碰。
2. **原有核心 CRUD 回归可信**：原有 8 个基线测试用例零修改，在 AI 运行的 3 种顺序及人工独立复现的随机种子下均 100% 通过。
3. **参数校验与基础筛选逻辑可信**：25 个新增用例通过实际请求响应与错误定位字段（`("query", field)`）证明 `page`/`limit`/`search`/`activated` 的 422 校验、大小写不敏感匹配、去首尾空格、空结果与组合筛选按确认规格工作。

### 5.2 仍需人工复核的重点（结合独立代码审查）
不能仅因“33 passed”就完全信任结果。除 AI 在报告中主动标注的未验证项外，**通过人工逐行审查 `tests/test_crud_api.py` 与 `app/user.py`，还发现 3 处测试全绿但并未真正证明的盲区**，以及若干业务与性能风险：

1. **测试覆盖的 3 处隐性盲区（人工代码审查新发现）**：
   - **排序方向未被真正验证**：`test_list_users_pagination` 仅断言两页拼接顺序与全量查询一致（`page1 + page2 == full`），未断言 `createdAt` 确实降序、同秒时 `id` 确实升序；即便代码把 `.desc()` 误写成 `.asc()`，全部 33 个用例仍会通过。
   - **默认 `limit=10` 截断未被充分验证**：`test_list_users_default_response_structure` 仅创建 1 条记录并断言 `1 <= results <= 10`，未在库内记录超过 10 条时验证默认确实截断为 10 条。
   - **通配符转义缺少正向命中测试**：`test_list_users_search_wildcards_are_literal` 仅验证了输入 `%`/`_` 不会误匹配普通用户（无假阳性），未验证姓名本身包含 `%`/`_` 时能够精确命中（无假阴性）。
2. **业务语义与性能边界风险**：
   - **`max_length=100` 判定时机**：FastAPI 参数校验发生在 `search.strip()` 之前（例如 95 个字符加 10 个空格会返回 `422`），需人工确认是否符合产品预期。
   - **索引失效与性能未测**：`func.lower(models.User.first_name/last_name)` 会使表上已有普通索引失效；且未做大数据量与并发压测。
   - **排序变更与布尔解析兼容性**：新增 `ORDER BY createdAt DESC` 改变了原接口返回顺序，需确认上游调用方兼容性；`activated` 在 Pydantic 默认规则下除 `true`/`false` 外也接受 `1`/`0`/`yes`/`no`/`on`/`off`。
3. **未执行验证项与范围外遗留问题**：
   - 真实 `uvicorn` 网络层联调、SQLite `lower()` 对非 ASCII（如中文/重音字符）大小写的局限、以及非 SQLite 数据库的 `LIKE ... ESCAPE` 行为均标为 `[未验证]`，上线前需按部署环境人工补测。
   - AI 在严守红线前提下额外记录了 4 项范围外观察（如 `conftest.py` 跨用例数据不回滚、`delete_user` 将 404 误捕获为 500、`schemas.py` 与 `models.py` 中 `activated` 默认值不一致、Pydantic v2 弃用方法），均已确认未被擅自改动，留待后续单独立项修复。

---
---

## 附录

### 附录 A：关键交互记录（两轮提示词与截图证据）

> 说明：以下为新开干净对话中实际触发 `fastapi-safe-change` Skill 的完整两轮交互记录，已去除本机个人路径与无关敏感信息。

#### 第一轮：发起需求（刻意保留模糊点以测试“先询问再动手”）

**用户提示词**：
```text
请使用本项目中的 fastapi-safe-change skill，帮我完善 GET /api/users/ 用户列表接口：
1. 新增按 activated 状态筛选的可选查询参数；
2. 补齐分页参数 page 和 limit 的合法范围校验，非法参数返回 422；
3. 完善 search 搜索逻辑并补充完整的单元测试，保证原有功能不受影响。
```

**AI 返回（Phase 1 改前确认闸门，未改动任何文件）**：
- 值得查看点：主动声明未动任何文件，提出 6 个关键澄清问题（含分页排序稳定性），明确范围白名单与 9 条验收标准，并提示 `conftest.py` 隔离风险但坚持不越界修改。

![第一轮交互-需求理解与待确认问题](./assets/first-use/image_1-1.png)
![第一轮交互-拟修改文件清单与验收标准](./assets/first-use/image_1-2.png)
![第一轮交互-验收标准与测试隔离风险说明](./assets/first-use/image_1-3.png)

#### 第二轮：人工逐条确认方案，放行实施与证据验收

**用户提示词**：
```text
确认你的方案和修改范围（只改 app/user.py 和 tests/test_crud_api.py），6 个待确认问题回复如下：
1. 同意：page >= 1（默认 1），1 <= limit <= 100（默认 10）。
2. 选 B：search 匹配 first_name 或 last_name。
3. 同意：search 不区分大小写。
4. 同意：先去除 search 首尾空格，去空后为空字符串视为不筛选，并增加 max_length=100（超出返回 422）。
5. 同意：按 createdAt 降序、再按 id 升序排序，保证分页顺序稳定。
6. 同意：results 保持当前页条数不变，不新增 total 字段。

请按确认后的方案实施修改，并在完成后严格按 skill 要求运行验证命令、检查 git diff，并输出完整的 5 段式交付报告。
```

**AI 返回（Phase 2–4 实施、实跑验证与 5 段式证据交付）**：
- 值得查看点：附带 `git diff --stat`、3 种执行顺序下的实跑测试记录、逐条验收核对、5 项显式 `[未验证]` 清单，以及人工复核建议与范围外观察记录。

![第二轮交互-确认回复与改动摘要](./assets/first-use/image_2-1.png)
![第二轮交互-实际改动明细与受保护文件确认](./assets/first-use/image_2-2.png)
![第二轮交互-实际执行的检查与证据表](./assets/first-use/image_2-3.png)
![第二轮交互-验收标准逐条核对与未验证项清单](./assets/first-use/image_2-4.png)
![第二轮交互-建议人工复核重点与范围外观察](./assets/first-use/image_2-5.png)

---

### 附录 B：实际代码变更（`git status` 与完整 `git diff`）

#### B.1 `git status --short` 与 `git diff --stat`
```text
 M app/user.py
 M tests/test_crud_api.py
?? .agents/

 app/user.py            |  26 ++++++-
 tests/test_crud_api.py | 202 +++++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 224 insertions(+), 4 deletions(-)
```

#### B.2 `app/user.py` 完整差异
```diff
diff --git a/app/user.py b/app/user.py
index 6f86a9f..d018c9c 100644
--- a/app/user.py
+++ b/app/user.py
@@ -1,8 +1,9 @@
 import app.schemas as schemas
 import app.models as models
+from sqlalchemy import func, or_
 from sqlalchemy.orm import Session
 from sqlalchemy.exc import IntegrityError
-from fastapi import Depends, HTTPException, status, APIRouter
+from fastapi import Depends, HTTPException, status, APIRouter, Query
 from app.database import get_db
 
 router = APIRouter()
@@ -133,13 +134,30 @@ def delete_user(userId: str, db: Session = Depends(get_db)):
     "/", status_code=status.HTTP_200_OK, response_model=schemas.ListUserResponse
 )
 def get_users(
-    db: Session = Depends(get_db), limit: int = 10, page: int = 1, search: str = ""
+    db: Session = Depends(get_db),
+    limit: int = Query(10, ge=1, le=100),
+    page: int = Query(1, ge=1),
+    search: str = Query("", max_length=100),
+    activated: bool | None = Query(None),
 ):
     skip = (page - 1) * limit
 
+    query = db.query(models.User)
+
+    keyword = search.strip().lower()
+    if keyword:
+        query = query.filter(
+            or_(
+                func.lower(models.User.first_name).contains(keyword, autoescape=True),
+                func.lower(models.User.last_name).contains(keyword, autoescape=True),
+            )
+        )
+
+    if activated is not None:
+        query = query.filter(models.User.activated == activated)
+
     users = (
-        db.query(models.User)
-        .filter(models.User.first_name.contains(search))
+        query.order_by(models.User.createdAt.desc(), models.User.id.asc())
         .limit(limit)
         .offset(skip)
         .all()
```

#### B.3 `tests/test_crud_api.py` 完整差异
```diff
diff --git a/tests/test_crud_api.py b/tests/test_crud_api.py
index a5c40f7..0a4014b 100644
--- a/tests/test_crud_api.py
+++ b/tests/test_crud_api.py
@@ -1,4 +1,7 @@
 import time
+import uuid
+
+import pytest
 
 
 def test_root(test_client):
@@ -104,3 +107,202 @@ def test_update_user_doesnt_exist(test_client, user_id, user_payload_updated):
     assert response.status_code == 404
     response_json = response.json()
     assert response_json["detail"] == f"No User with this id: `{user_id}` found"
+
+
+# ---------------------------------------------------------------------------
+# GET /api/users/ list endpoint: search / activated filter / pagination
+# ---------------------------------------------------------------------------
+
+
+def _unique_tag() -> str:
+    """Unique lowercase tag so assertions don't depend on other rows in the DB."""
+    return "qx" + uuid.uuid4().hex[:10]
+
+
+def _create_user(test_client, first_name, last_name, activated=False) -> str:
+    user_id = str(uuid.uuid4())
+    response = test_client.post(
+        "/api/users/",
+        json={
+            "id": user_id,
+            "first_name": first_name,
+            "last_name": last_name,
+            "activated": activated,
+        },
+    )
+    assert response.status_code == 201
+    return user_id
+
+
+def _list_users(test_client, **params):
+    response = test_client.get("/api/users/", params=params)
+    assert response.status_code == 200
+    body = response.json()
+    assert body["results"] == len(body["users"])
+    return body
+
+
+def _ids(body) -> list:
+    return [u["id"] for u in body["users"]]
+
+
+def test_list_users_default_response_structure(test_client):
+    _create_user(test_client, f"{_unique_tag()}Ann", "Smith")
+
+    response = test_client.get("/api/users/")
+    assert response.status_code == 200
+    body = response.json()
+    assert set(body.keys()) == {"status", "results", "users"}
+    assert body["status"] == "Success"
+    assert 1 <= body["results"] <= 10  # default limit is 10
+    assert body["results"] == len(body["users"])
+
+
+def test_list_users_search_matches_first_or_last_name(test_client):
+    tag = _unique_tag()
+    by_first = _create_user(test_client, f"{tag}Ann", "Smith")
+    by_last = _create_user(test_client, "Bob", f"{tag}Lee")
+    _create_user(test_client, "Carl", "Other")
+
+    body = _list_users(test_client, search=tag)
+    assert set(_ids(body)) == {by_first, by_last}
+
+
+def test_list_users_search_is_case_insensitive(test_client):
+    tag = _unique_tag()
+    user_a = _create_user(test_client, f"{tag}Ann", "Smith")
+    user_b = _create_user(test_client, "Bob", f"{tag.upper()}Lee")
+
+    for keyword in (tag, tag.upper(), tag.capitalize()):
+        body = _list_users(test_client, search=keyword)
+        assert set(_ids(body)) == {user_a, user_b}
+
+
+def test_list_users_search_strips_whitespace(test_client):
+    tag = _unique_tag()
+    user_a = _create_user(test_client, f"{tag}Ann", "Smith")
+
+    body = _list_users(test_client, search=f"   {tag}  ")
+    assert _ids(body) == [user_a]
+
+
+def test_list_users_blank_search_means_no_filter(test_client):
+    _create_user(test_client, f"{_unique_tag()}Ann", "Smith")
+
+    unfiltered = _list_users(test_client, limit=100)
+    blank = _list_users(test_client, limit=100, search="    ")
+    assert blank["results"] >= 1
+    assert _ids(blank) == _ids(unfiltered)
+
+
+def test_list_users_search_no_match_returns_empty(test_client):
+    tag = _unique_tag()
+    _create_user(test_client, f"{tag}Ann", "Smith")
+
+    body = _list_users(test_client, search=f"{tag}nomatch")
+    assert body["status"] == "Success"
+    assert body["results"] == 0
+    assert body["users"] == []
+
+
+def test_list_users_search_wildcards_are_literal(test_client):
+    tag = _unique_tag()
+    _create_user(test_client, f"{tag}Ann", "Smith")
+
+    for keyword in (f"{tag}%", f"{tag}_nn"):
+        body = _list_users(test_client, search=keyword)
+        assert body["results"] == 0
+
+
+def test_list_users_filter_by_activated(test_client):
+    tag = _unique_tag()
+    active = _create_user(test_client, f"{tag}On", "Smith", activated=True)
+    inactive = _create_user(test_client, f"{tag}Off", "Smith", activated=False)
+
+    body = _list_users(test_client, search=tag)
+    assert set(_ids(body)) == {active, inactive}
+
+    body = _list_users(test_client, search=tag, activated="true")
+    assert _ids(body) == [active]
+    assert body["users"][0]["activated"] is True
+
+    body = _list_users(test_client, search=tag, activated="false")
+    assert _ids(body) == [inactive]
+    assert body["users"][0]["activated"] is False
+
+
+def test_list_users_filter_by_activated_without_search(test_client):
+    _create_user(test_client, f"{_unique_tag()}On", "Smith", activated=True)
+    _create_user(test_client, f"{_unique_tag()}Off", "Smith", activated=False)
+
+    active = _list_users(test_client, limit=100, activated="true")
+    assert active["results"] >= 1
+    assert all(u["activated"] is True for u in active["users"])
+
+    inactive = _list_users(test_client, limit=100, activated="false")
+    assert inactive["results"] >= 1
+    assert all(u["activated"] is False for u in inactive["users"])
+
+
+def test_list_users_search_and_activated_combined_no_match(test_client):
+    tag = _unique_tag()
+    _create_user(test_client, f"{tag}Off", "Smith", activated=False)
+
+    body = _list_users(test_client, search=tag, activated="true")
+    assert body["results"] == 0
+    assert body["users"] == []
+
+
+def test_list_users_pagination(test_client):
+    tag = _unique_tag()
+    created = {_create_user(test_client, f"{tag}User{i}", "Smith") for i in range(3)}
+
+    full = _list_users(test_client, search=tag, limit=100)
+    assert set(_ids(full)) == created
+
+    page1 = _list_users(test_client, search=tag, limit=2, page=1)
+    page2 = _list_users(test_client, search=tag, limit=2, page=2)
+    page3 = _list_users(test_client, search=tag, limit=2, page=3)
+
+    assert page1["results"] == 2
+    assert page2["results"] == 1
+    assert page3["results"] == 0
+    assert not set(_ids(page1)) & set(_ids(page2))
+    # Ordering is deterministic, so pages concatenate to the full ordered list.
+    assert _ids(page1) + _ids(page2) == _ids(full)
+
+
+@pytest.mark.parametrize(
+    "params",
+    [
+        {"limit": 1},
+        {"limit": 100},
+        {"page": 1},
+        {"page": 999},
+        {"search": "a" * 100},
+    ],
+)
+def test_list_users_boundary_params_accepted(test_client, params):
+    response = test_client.get("/api/users/", params=params)
+    assert response.status_code == 200
+
+
+@pytest.mark.parametrize(
+    "params, field",
+    [
+        ({"page": 0}, "page"),
+        ({"page": -1}, "page"),
+        ({"page": "abc"}, "page"),
+        ({"limit": 0}, "limit"),
+        ({"limit": -5}, "limit"),
+        ({"limit": 101}, "limit"),
+        ({"limit": "abc"}, "limit"),
+        ({"search": "a" * 101}, "search"),
+        ({"activated": "notabool"}, "activated"),
+    ],
+)
+def test_list_users_invalid_params_return_422(test_client, params, field):
+    response = test_client.get("/api/users/", params=params)
+    assert response.status_code == 422
+    locs = [tuple(err["loc"]) for err in response.json()["detail"]]
+    assert ("query", field) in locs
```

---

### 附录 C：实际测试输出（独立复现 `pytest -v`，已脱敏本机路径）

```text
$ .\.venv\Scripts\pytest.exe -v
============================= test session starts =============================
platform win32 -- Python 3.12.3, pytest-8.2.2, pluggy-1.7.0 -- <project-root>\.venv\Scripts\python.exe
cachedir: .pytest_cache
Using --randomly-seed=1717635860
rootdir: <project-root>
configfile: pytest.ini
plugins: anyio-4.16.0, randomly-3.15.0
collecting ... collected 33 items

tests/test_crud_api.py::test_list_users_invalid_params_return_422[params6-limit] PASSED [  3%]
tests/test_crud_api.py::test_root PASSED                                 [  6%]
tests/test_crud_api.py::test_list_users_boundary_params_accepted[params4] PASSED [  9%]
tests/test_crud_api.py::test_list_users_boundary_params_accepted[params2] PASSED [ 12%]
tests/test_crud_api.py::test_list_users_invalid_params_return_422[params4-limit] PASSED [ 15%]
tests/test_crud_api.py::test_list_users_default_response_structure PASSED [ 18%]
tests/test_crud_api.py::test_list_users_search_strips_whitespace PASSED  [ 21%]
tests/test_crud_api.py::test_list_users_blank_search_means_no_filter PASSED [ 24%]
tests/test_crud_api.py::test_list_users_pagination PASSED                [ 27%]
tests/test_crud_api.py::test_list_users_search_and_activated_combined_no_match PASSED [ 30%]
tests/test_crud_api.py::test_create_delete_user PASSED                   [ 33%]
tests/test_crud_api.py::test_create_get_user PASSED                      [ 36%]
tests/test_crud_api.py::test_list_users_boundary_params_accepted[params3] PASSED [ 39%]
tests/test_crud_api.py::test_list_users_search_wildcards_are_literal PASSED [ 42%]
tests/test_crud_api.py::test_list_users_invalid_params_return_422[params2-page] PASSED [ 45%]
tests/test_crud_api.py::test_list_users_filter_by_activated_without_search PASSED [ 48%]
tests/test_crud_api.py::test_create_update_user PASSED                   [ 51%]
tests/test_crud_api.py::test_list_users_boundary_params_accepted[params0] PASSED [ 54%]
tests/test_crud_api.py::test_list_users_invalid_params_return_422[params0-page] PASSED [ 57%]
tests/test_crud_api.py::test_update_user_doesnt_exist PASSED             [ 60%]
tests/test_crud_api.py::test_get_user_not_found PASSED                   [ 63%]
tests/test_crud_api.py::test_list_users_search_matches_first_or_last_name PASSED [ 66%]
tests/test_crud_api.py::test_list_users_invalid_params_return_422[params8-activated] PASSED [ 69%]
tests/test_crud_api.py::test_list_users_invalid_params_return_422[params3-limit] PASSED [ 72%]
tests/test_crud_api.py::test_list_users_boundary_params_accepted[params1] PASSED [ 75%]
tests/test_crud_api.py::test_list_users_invalid_params_return_422[params1-page] PASSED [ 78%]
tests/test_crud_api.py::test_list_users_search_no_match_returns_empty PASSED [ 81%]
tests/test_crud_api.py::test_list_users_invalid_params_return_422[params5-limit] PASSED [ 84%]
tests/test_crud_api.py::test_update_user_wrong_payload PASSED            [ 87%]
tests/test_crud_api.py::test_create_user_wrong_payload PASSED            [ 90%]
tests/test_crud_api.py::test_list_users_filter_by_activated PASSED       [ 93%]
tests/test_crud_api.py::test_list_users_invalid_params_return_422[params7-search] PASSED [ 96%]
tests/test_crud_api.py::test_list_users_search_is_case_insensitive PASSED [100%]

============================= 33 passed in 1.28s ==============================
```
