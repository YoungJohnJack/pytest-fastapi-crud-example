---
name: fastapi-safe-change
description: >-
  Enforces a confirm-first, scope-guarded, evidence-verified workflow for making
  small backend API changes and writing pytest tests in the FastAPI User Service
  repository (pytest-fastapi-crud-example). Use this skill whenever the user asks
  to add or modify FastAPI endpoints, query parameters, validation rules, or unit
  tests in this repository.
---

# FastAPI Safe Change & Verification Skill

This skill enforces stability, scope discipline, and evidence-backed reporting
when modifying the FastAPI User Service (`pytest-fastapi-crud-example`).

> **Attribution & License**
> Adapted from `verification-before-completion` in
> [obra/superpowers](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md)
> (MIT License, Copyright (c) 2025 Jesse Vincent; see
> [LICENSE-THIRD-PARTY.txt](./LICENSE-THIRD-PARTY.txt)).
> Customized for this repository with a pre-edit confirmation gate, strict file
> scope guardrails, project-specific `pytest` verification commands, and explicit
> `[未验证]` / manual-review reporting.

---

## Core Iron Laws

1. **No Edits Before Confirmation**: Do NOT edit any source or test file until
   you have presented your understanding, open questions, planned file list, and
   acceptance criteria, and received explicit user confirmation.
2. **No Guessing**: If any requirement detail is ambiguous or underspecified,
   ask the user instead of assuming defaults or inventing behavior.
3. **Strict Scope Boundary**: Never modify files outside the approved scope and
   never perform opportunistic refactoring of unrelated code.
4. **No Completion Claims Without Fresh Evidence**: Never claim "已完成",
   "测试通过", or "原有功能未受影响" without running fresh verification commands
   after the final edit and inspecting their actual output and exit codes.
5. **Explicit `[未验证]` Disclosure**: Any check not actually executed MUST be
   explicitly marked `[未验证]` with the concrete reason.

---

## Repository Scope Guardrails

- **Default allowed files** for User API tasks:
  - `app/user.py`
  - `tests/test_crud_api.py`
  - `app/schemas.py` *(only if a schema change is explicitly confirmed in Phase 1)*
- **Protected files (DO NOT modify unless the user explicitly approves)**:
  - `app/models.py`, `app/database.py`, `app/main.py`
  - `tests/conftest.py`
  - `pyproject.toml`, `requirements.txt`, `poetry.lock`, `pytest.ini`, `.gitignore`
- **Out-of-scope code**:
  - Do NOT edit unrelated routes (e.g., `create_user`, `get_user`, `update_user`,
    `delete_user`) when working on `get_users`, and vice versa.
  - If you notice a bug or code smell outside the requested scope, leave it
    untouched and note it under **Out-of-Scope Observations** in your report.

---

## Phase 1: Pre-Edit Confirmation Gate (Required Before Any Edit)

1. Read only the relevant repository files (`app/user.py`, `app/schemas.py`,
   `tests/test_crud_api.py`) to understand existing routes, schemas, and tests.
2. **STOP before modifying any file** and present the following confirmation
   table/checklist to the user:
   - **需求理解**：用条目列出你将实现的具体功能与行为。
   - **待确认问题**：列出所有不明确或有多种实现方案的细节（例如：关键字匹配哪些字段、是否区分大小写、分页参数上下限与默认值、非法参数返回状态码、是否保持旧响应结构不变）。若确实无歧义，明确写“无待确认问题”。
   - **拟修改文件清单**：逐一列出计划修改的文件及每个文件的改动范围，并确认未触碰受保护文件。
   - **验收标准**：给出编号、可测试的完成标准（必须包含“原有 8 个基线用例全部通过”）。
3. Ask the user to confirm the plan and answer any open questions.
4. **Wait for user confirmation** before calling any file-edit tool.

---

## Phase 2: Minimal Scoped Implementation

After the user confirms Phase 1:

1. Implement only the confirmed requirements within the approved file list.
2. Keep existing endpoints and default behavior backward-compatible for callers
   that omit new optional query parameters.
3. Prefer FastAPI / Pydantic native parameter validation (`Query(...)`) so
   invalid inputs consistently return HTTP `422` without ad-hoc boilerplate.
4. Add focused `pytest` test cases in `tests/test_crud_api.py` covering:
   - Default behavior (backward compatibility)
   - New filter/query behavior (including combined conditions and empty matches)
   - Pagination behavior (valid `page` and `limit`)
   - Boundary / invalid inputs (expecting `422`)

---

## Phase 3: Evidence-Before-Completion Gate

After the **final** code edit, execute all verification steps in the repository
root (`pytest-fastapi-crud-example`) and read the complete outputs:

1. **Run the full test suite** (verifies both new tests and all 8 baseline tests):
   ```powershell
   .\.venv\Scripts\pytest.exe -v
   ```
   - Check the exit code (`0`) and exact passed/failed counts.
   - Note that `pytest-randomly` is installed; confirm tests do not depend on
     execution order or leak SQLite state across tests.
2. **Verify change scope via Git**:
   ```powershell
   git status --short
   git diff --stat
   ```
   - Confirm only approved files were modified and no temporary/unwanted files
     were introduced.
3. **Inspect the actual diff**:
   ```powershell
   git diff
   ```
   - Verify no unintended formatting churn, debug statements, or out-of-scope
     edits exist.

### Red Flags — STOP Immediately If You Notice Yourself:
- Saying "应该通过了", "理论上没问题", or "已修复" without fresh command output.
- Relying on test results from before your last edit.
- Skipping `git diff --stat` when claiming no out-of-scope files were touched.
- Claiming a check passed when it was never executed.

---

## Phase 4: Mandatory Delivery Report Format

Your final response MUST include these 5 sections in Chinese:

### 1. 实际改动摘要
- 贴出 `git diff --stat` 结果，并按文件简述每一处实际改动；明确说明哪些受保护文件未被修改。

### 2. 实际执行的检查与证据
- 列出每条实际运行的命令、退出码，以及关键原始输出摘要（例如 `pytest -v` 的总用例数、通过数、失败数，明确原有 8 个基线用例是否全部通过）。

### 3. 验收标准逐条核对
- 逐条对照 Phase 1 确认的验收标准，标注状态：`已验证（附对应测试/命令证据）` 或 `[未验证]（说明原因）`。

### 4. 未验证项清单
- 明确列出本次**未实际执行**的检查项，并逐条标注 `[未验证]` 及原因（例如：未启动 `uvicorn` 进行真实 HTTP 联调、未运行 `ruff`/`mypy` 静态检查、未做大数据量或并发压测等）。

### 5. 建议人工复核重点（及范围外观察）
- 指出即使测试通过仍需开发者人工核对的风险点（例如：新增测试断言是否覆盖真实边界、SQLite `contains` 在大小写或特殊字符上的行为、需求语义是否与业务预期一致）。
- 如有在阅读代码过程中发现的**范围外潜在问题**，仅做记录说明，不擅自修改。
