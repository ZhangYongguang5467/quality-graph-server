# TASK-002 实施进度（待继续）

## 当前状态
TASK-002 计划已审批通过，尚未开始编码。

## Git 分支
- 当前分支：`develop`
- 最新提交：`f36957f` feat(TASK-001): add Redis DI and enhance /health endpoint

## Docker 服务
明天启动前需要先运行：
```bash
docker compose up -d
```

## TASK-002 待实现清单（按顺序）

### 1. 修改 `app/models/project.py`
- Project 增加：project_code(unique/indexed), project_type, status(default="active"), milestone_plan(JSON), dingtalk_webhook_url
- Project 重命名：name→project_name, stage→current_stage
- ProjectMember 增加：phone, dingtalk_id, UniqueConstraint(project_id, user_name, role)

### 2. 新建 `app/models/project_stage.py`
- project_id(FK CASCADE), stage_name, status(default="not_started"), entered_at, completed_at
- UniqueConstraint(project_id, stage_name), Index: idx_ps_project_stage, idx_ps_status

### 3. 新建 `app/models/quality_rule.py`
- stage_name, rule_code(unique), rule_name, check_items(JSON), data_source, threshold(JSON), collect_type, description, is_active
- Index: idx_qr_stage, idx_qr_collect_type

### 4. 新建 `app/models/metric_record.py`
- project_id(FK CASCADE), stage_name, rule_code, metric_data(JSON), source_system, collect_type, collected_at, is_valid
- Index: idx_mr_project_stage, idx_mr_rule, idx_mr_collected_at

### 5. 新建 `app/models/push_log.py`
- project_id(FK CASCADE), stage_name, push_type, template_code, trigger_type, recipients(JSON), content, status, error_msg, retry_count, pushed_at
- Index: idx_pl_project_stage, idx_pl_status, idx_pl_pushed_at

### 6. 新建 `app/models/stage_change_log.py`
- project_id(FK CASCADE), from_stage, to_stage, trigger_event, changed_by, changed_at
- Index: idx_scl_project

### 7. 修改 `app/models/__init__.py` — 导出所有模型
### 8. 修改 `migrations/env.py` — import app.models
### 9. 新建 5 个 Repository（project_stage/quality_rule/metric_record/push_log/stage_change_log）
### 10. 修改 `app/schemas/project.py` — 同步字段
### 11. 生成 Alembic 迁移并验证建表

## 已有模式参考
- Base/TimestampMixin/UUIDPrimaryKeyMixin 在 `app/models/base.py`
- AbstractRepository 在 `app/models/repositories/abstract_repository.py`
- ProjectStage 枚举在 `app/enums/project_stage.py`（6 个阶段）

## 整体进度
- ✅ TASK-001 完成（含代码审查修复）
- ✅ TASK-002 完成（6 个模型 + 5 个 Repository + Schema 同步 + 迁移 a1e77afe3f60）
- 🔲 TASK-003 ~ TASK-008 未开始

## 下次启动后待执行
```bash
docker compose up -d postgres redis
pipenv run alembic revision --autogenerate -m "task-002 add domain models"
# Review migration: check name→project_name and stage→current_stage are ALTER not DROP+ADD
pipenv run alembic upgrade head
```
