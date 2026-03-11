# Dify 企业权限扩展设计文档

**日期**: 2026-03-11
**状态**: 设计中
**方案**: 扩展表 + 独立模块（方案一）

---

## 1. 概述

### 1.1 背景

Dify 现有的权限系统基于租户（Tenant）和角色（Role）隔离，缺乏以下企业级功能：
- 部门管理
- 密级管理
- 基于部门和密级的应用/知识库访问控制

### 1.2 目标

在不影响 Dify 版本升级的前提下，实现以下功能：

| 功能 | 说明 |
|------|------|
| 用户名唯一性 | 新增独立的 username 字段作为企业唯一标识 |
| 部门管理 | 树形结构，支持多级部门 |
| 密级管理 | 机密(10) > 秘密(20) > 内部(30) > 非密(40)，预留编码 |
| 账户状态 | 启用/停用 |
| 应用可见性 | 混合模式（作用域 + 密级 + 额外授权） |
| 文档密级 | 文档独立密级，知识库为包含文档的最高密级 |

### 1.3 设计原则

1. **完全隔离**: 所有新增代码放在 `extensions/enterprise/` 目录
2. **可回退**: 通过数据库迁移可完全卸载
3. **向后兼容**: 不修改 Dify 原有表结构，使用关联表
4. **安全优先**: 权限校验在后端强制执行

---

## 2. 数据库设计

### 2.1 表结构概览

```
enterprise_accounts          # 企业用户扩展表
enterprise_departments       # 部门表（树形结构）
enterprise_apps              # 应用扩展表
enterprise_app_permissions   # 应用授权表
enterprise_datasets          # 知识库扩展表
enterprise_documents         # 文档扩展表
enterprise_classification_levels  # 密级配置表
```

### 2.2 详细表定义

#### 2.2.1 enterprise_accounts（企业用户扩展）

```sql
CREATE TABLE enterprise_accounts (
    id UUID PRIMARY KEY,
    account_id UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    username VARCHAR(64) UNIQUE NOT NULL,
    department_id UUID REFERENCES enterprise_departments(id),
    classification_level SMALLINT NOT NULL DEFAULT 30,
    status VARCHAR(16) NOT NULL DEFAULT 'enabled',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(account_id)
);

CREATE INDEX idx_enterprise_accounts_username ON enterprise_accounts(username);
CREATE INDEX idx_enterprise_accounts_department ON enterprise_accounts(department_id);
CREATE INDEX idx_enterprise_accounts_classification ON enterprise_accounts(classification_level);
```

#### 2.2.2 enterprise_departments（部门表）

```sql
CREATE TABLE enterprise_departments (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    parent_id UUID REFERENCES enterprise_departments(id),
    name VARCHAR(128) NOT NULL,
    path VARCHAR(1024) NOT NULL,
    level INT NOT NULL DEFAULT 0,
    sort_order INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_enterprise_departments_tenant ON enterprise_departments(tenant_id);
CREATE INDEX idx_enterprise_departments_parent ON enterprise_departments(parent_id);
CREATE INDEX idx_enterprise_departments_path ON enterprise_departments(path);
```

#### 2.2.3 enterprise_apps（应用扩展）

```sql
CREATE TABLE enterprise_apps (
    id UUID PRIMARY KEY,
    app_id UUID NOT NULL REFERENCES apps(id) ON DELETE CASCADE,
    scope VARCHAR(32) NOT NULL DEFAULT 'department',
    classification_level SMALLINT NOT NULL DEFAULT 30,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(app_id)
);

CREATE INDEX idx_enterprise_apps_classification ON enterprise_apps(classification_level);
```

#### 2.2.4 enterprise_app_permissions（应用授权）

```sql
CREATE TABLE enterprise_app_permissions (
    id UUID PRIMARY KEY,
    enterprise_app_id UUID NOT NULL REFERENCES enterprise_apps(id) ON DELETE CASCADE,
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    department_id UUID REFERENCES enterprise_departments(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(enterprise_app_id, account_id, department_id)
);

CREATE INDEX idx_enterprise_app_permissions_app ON enterprise_app_permissions(enterprise_app_id);
CREATE INDEX idx_enterprise_app_permissions_account ON enterprise_app_permissions(account_id);
CREATE INDEX idx_enterprise_app_permissions_department ON enterprise_app_permissions(department_id);
```

#### 2.2.5 enterprise_datasets（知识库扩展）

```sql
CREATE TABLE enterprise_datasets (
    id UUID PRIMARY KEY,
    dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    classification_level SMALLINT NOT NULL DEFAULT 30,
    calculated_level SMALLINT NOT NULL DEFAULT 30,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(dataset_id)
);
```

#### 2.2.6 enterprise_documents（文档扩展）

```sql
CREATE TABLE enterprise_documents (
    id UUID PRIMARY KEY,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    classification_level SMALLINT NOT NULL DEFAULT 30,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(document_id)
);

CREATE INDEX idx_enterprise_documents_classification ON enterprise_documents(classification_level);
```

#### 2.2.7 enterprise_classification_levels（密级配置）

```sql
CREATE TABLE enterprise_classification_levels (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    code SMALLINT UNIQUE NOT NULL,
    name VARCHAR(32) NOT NULL,
    level INT NOT NULL,
    sort_order INT NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 默认数据
INSERT INTO enterprise_classification_levels (tenant_id, code, name, level, sort_order) VALUES
('system', 10, '机密', 4, 1),
('system', 20, '秘密', 3, 2),
('system', 30, '内部', 2, 3),
('system', 40, '非密', 1, 4);
```

### 2.3 密级编码规范

| 编码 | 名称 | 级别 | 说明 |
|------|------|------|------|
| 10 | 机密 | 4 | 最高密级 |
| 20 | 秘密 | 3 | |
| 30 | 内部 | 2 | 默认值 |
| 40 | 非密 | 1 | 最低密级 |

预留编码：5、15、25、35、45-255 供未来扩展。

---

## 3. 后端架构

### 3.1 目录结构

```
api/extensions/enterprise/
├── __init__.py
├── models/
│   ├── __init__.py
│   ├── enterprise_account.py
│   ├── enterprise_department.py
│   ├── enterprise_app.py
│   ├── enterprise_dataset.py
│   ├── enterprise_document.py
│   └── classification_level.py
├── services/
│   ├── __init__.py
│   ├── enterprise_account_service.py
│   ├── department_service.py
│   ├── permission_service.py
│   └── classification_service.py
├── controllers/
│   ├── __init__.py
│   ├── department.py
│   ├── account.py
│   └── classification.py
├── libs/
│   ├── __init__.py
│   └── permission_helper.py
├── middleware/
│   ├── __init__.py
│   └── permission_filter.py
└── migrations/
    └── versions/
        └── 2026_03_11_init_enterprise_extensions.py
```

### 3.2 核心服务

#### 3.2.1 PermissionService

权限判断核心服务，提供以下方法：

- `can_access_app()`: 判断用户是否可以访问应用
- `can_access_dataset()`: 判断用户是否可以访问知识库
- `filter_accessible_apps()`: 过滤用户可访问的应用列表

权限判断规则：

1. owner/admin 不受部门和密级限制
2. editor/normal/dataset_operator 受以下限制：
   - 应用 scope = "department" → 必须同部门或子部门
   - 应用 scope = "company" → 可见
   - 用户密级 >= 应用密级 → 可见
3. 额外授权可以绕过上述限制

#### 3.2.2 DepartmentService

部门管理服务，提供以下方法：

- `is_in_department_or_subtree()`: 检查是否在部门或子部门中
- `get_subtree_departments()`: 获取部门树（包括所有子部门）
- `get_department_tree()`: 获取完整的部门树结构

#### 3.2.3 装饰器和中间件

- `@check_app_permission`: 应用访问权限检查装饰器
- `@check_dataset_permission`: 知识库访问权限检查装饰器
- `PermissionFilterMiddleware`: 查询自动过滤中间件

### 3.3 API 端点

```
GET    /console/api/enterprise/departments        # 获取部门列表
POST   /console/api/enterprise/departments        # 创建部门
PUT    /console/api/enterprise/departments/:id    # 更新部门
DELETE /console/api/enterprise/departments/:id    # 删除部门
GET    /console/api/enterprise/departments/tree   # 获取部门树

GET    /console/api/enterprise/accounts           # 获取企业用户列表
PUT    /console/api/enterprise/accounts/:id       # 更新企业用户信息

GET    /console/api/enterprise/classifications    # 获取密级配置
POST   /console/api/enterprise/classifications    # 创建密级配置
PUT    /console/api/enterprise/classifications/:id # 更新密级配置

POST   /console/api/enterprise/apps/:app_id/grant # 授权应用访问
DELETE /console/api/enterprise/apps/:app_id/revoke # 撤销应用访问
```

---

## 4. 前端架构

### 4.1 目录结构

```
web/extensions/enterprise/
├── components/
│   ├── department-tree-selector/
│   ├── classification-selector/
│   ├── permission-config/
│   └── account-status-badge/
├── hooks/
│   ├── useEnterpriseAccount.ts
│   ├── useDepartmentTree.ts
│   ├── useAppPermissions.ts
│   └── useDatasetPermissions.ts
├── services/
│   ├── enterprise.ts
│   ├── department.ts
│   └── classification.ts
├── types/
│   ├── enterprise.ts
│   ├── department.ts
│   └── classification.ts
├── utils/
│   ├── permission-filter.ts
│   └── classification-compare.ts
├── i18n/zh-CN/
│   ├── enterprise.ts
│   ├── department.ts
│   └── classification.ts
└── pages/
    ├── departments/
    ├── accounts/
    └── classifications/
```

### 4.2 核心 Hooks

#### useAppPermissions

```typescript
interface UseAppPermissionsResult {
  filterAccessibleApps: (apps: App[]) => App[]
  canAccessApp: (app: App) => boolean
}
```

应用列表过滤 Hook，根据用户角色、部门、密级过滤可见应用。

#### useDepartmentTree

```typescript
interface UseDepartmentTreeResult {
  tree: DepartmentTree[] | null
  loading: boolean
  refresh: () => Promise<void>
  addDepartment: (parentId, name) => Promise<void>
  updateDepartment: (id, name) => Promise<void>
  deleteDepartment: (id) => Promise<void>
  moveDepartment: (id, newParentId) => Promise<void>
}
```

部门树管理 Hook，提供部门树的增删改查操作。

### 4.3 核心组件

#### DepartmentTreeSelector

部门树选择器组件，支持：
- 树形结构展示
- 展开/折叠子部门
- 单选部门

#### ClassificationSelector

密级选择器组件，支持：
- 密级下拉选择
- 颜色区分不同密级

### 4.4 类型定义

```typescript
// 企业用户
interface EnterpriseAccount {
  id: string
  account_id: string
  username: string
  department_id?: string
  classification_level: ClassificationLevel
  status: 'enabled' | 'disabled'
}

// 部门
interface Department {
  id: string
  parent_id?: string
  name: string
  path: string
  level: number
}

// 密级
type ClassificationLevel = 10 | 20 | 30 | 40
```

---

## 5. 权限判断逻辑

### 5.1 应用访问权限

```python
def can_access_app(account, app, enterprise_app):
    # 1. owner/admin 不受限制
    if account.role in ['owner', 'admin']:
        return True

    # 2. 检查额外授权
    if is_explicitly_granted(account.id, app.id):
        return True

    # 3. 检查账户状态
    if enterprise_account.status != 'enabled':
        return False

    # 4. 检查密级
    if account.classification_level < app.classification_level:
        return False

    # 5. 检查部门
    if app.scope == 'department':
        if not is_in_department_or_subtree(
            account.department_id,
            app.department_id
        ):
            return False

    return True
```

### 5.2 知识库访问权限

结合 Dify 原有的 permission 字段和新的密级权限：

```python
def can_access_dataset(account, dataset, enterprise_dataset):
    # 1. owner/admin 不受限制
    if account.role in ['owner', 'admin']:
        return True

    # 2. 检查 Dify 原有权限
    if dataset.permission == 'only_me':
        if account.id != dataset.created_by:
            return False
    elif dataset.permission == 'partial_members':
        if not is_authorized(dataset.id, account.id):
            return False

    # 3. 检查密级
    if account.classification_level < enterprise_dataset.calculated_level:
        return False

    return True
```

### 5.3 权限矩阵示例

| 用户角色 | 用户部门 | 用户密级 | 应用作用域 | 应用密级 | 额外授权 | 结果 |
|----------|----------|----------|------------|----------|----------|------|
| admin | 研发部 | 30 | department | 10 | 无 | ✅ |
| normal | 研发部 | 30 | department | 30 | 无 | ✅ |
| normal | 市场部 | 30 | department | 30 | 无 | ❌ |
| normal | 市场部 | 30 | department | 30 | 有 | ✅ |
| normal | 研发部 | 40 | company | 10 | 无 | ❌ |
| normal | 研发部 | 20 | company | 30 | 无 | ✅ |

---

## 6. 与 Dify 原有系统的关系

### 6.1 角色系统（不修改）

保留 Dify 原有角色：owner、admin、editor、normal、dataset_operator。

### 6.2 集成方式

- 通过 `account_id` 外键关联 `accounts` 表
- 通过 `app_id` 外键关联 `apps` 表
- 通过 `dataset_id` 外键关联 `datasets` 表
- 通过 `document_id` 外键关联 `documents` 表

### 6.3 升级兼容

- 所有扩展表使用 ON DELETE CASCADE，删除主表记录时自动清理
- 通过唯一索引确保关联关系的一致性
- 卸载时删除扩展表即可，不影响原有功能

---

## 7. 实施计划

### 7.1 实施范围

- ✅ 管理后台界面
- ✅ 前端应用列表过滤
- ✅ 前端知识库列表过滤
- ✅ API 权限校验

### 7.2 技术栈

**后端**:
- Python 3.10+
- SQLAlchemy (Dify 现有)
- Flask (Dify 现有)

**前端**:
- TypeScript
- React (Dify 现有)
- Next.js (Dify 现有)

### 7.3 后续步骤

1. 调用 `writing-plans` 技能创建详细实施计划
2. 按计划逐步实现后端和前端功能
3. 编写单元测试和集成测试
4. 部署测试环境验证
5. 生产环境灰度发布

---

## 8. 风险与缓解

| 风险 | 缓解措施 |
|------|----------|
| 数据库迁移失败 | 提供回滚脚本，先在测试环境验证 |
| 性能影响 | 为查询字段添加索引，使用缓存 |
| 与 Dify 升级冲突 | 使用独立目录，不修改原有代码 |
| 权限判断错误 | 充分测试，代码审查 |

---

## 附录

### A. ER 图

```
accounts (Dify 原有)
    |
    | 1:1
    |
enterprise_accounts
    |
    | N:1
    |
enterprise_departments (自关联树形结构)

apps (Dify 原有)
    |
    | 1:1
    |
enterprise_apps
    |
    | 1:N
    |
enterprise_app_permissions (用户或部门授权)

datasets (Dify 原有)
    |
    | 1:1
    |
enterprise_datasets

documents (Dify 原有)
    |
    | 1:1
    |
enterprise_documents
```

### B. 变更记录

| 日期 | 版本 | 变更内容 |
|------|------|----------|
| 2026-03-11 | 0.1 | 初始设计 |
