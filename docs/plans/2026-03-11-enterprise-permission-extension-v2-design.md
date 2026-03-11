# Dify 企业权限扩展设计文档 v2.0

**日期**: 2026-03-11
**状态**: 设计中
**方案**: 扩展表 + 独立模块 + 权限缓存

---

## 1. 概述

### 1.1 背景

Dify 现有的权限系统基于租户（Tenant）和角色（Role）隔离，缺乏企业级功能：
- 无部门管理机制
- 无密级（保密等级）管理
- 无基于部门和密级的应用/知识库访问控制
- 用户名可重复，无法作为企业唯一标识

### 1.2 目标

在不影响 Dify 版本升级的前提下，实现以下功能：

| 功能 | 说明 |
|------|------|
| 用户名全局唯一性 | 新增独立的 username 字段，跨所有租户全局唯一 |
| 部门管理 | 树形结构，支持多级部门 |
| 密级管理 | 机密(10) > 秘密(20) > 内部(30) > 非密(40)，预留扩展编码 |
| 账户状态 | 启用(enabled)/停用(disabled)，独立于 Dify 原有状态 |
| 应用可见性 | 混合模式（作用域 + 密级 + 额外授权） |
| 文档密级 | 文档独立密级，知识库为包含文档的最高密级 |
| 用户同步 | 支持定时任务、Webhook、SSO自动创建 |
| 权限缓存 | Redis缓存权限判断结果，提升性能 |

### 1.3 设计原则

1. **完全隔离**: 所有新增代码放在 `api/extensions/enterprise/` 和 `web/extensions/enterprise/` 目录
2. **可回退**: 通过数据库迁移可完全卸载
3. **向后兼容**: 不修改 Dify 原有表结构，使用关联表
4. **安全优先**: 权限校验在后端强制执行
5. **性能优化**: 使用缓存减少数据库查询

---

## 2. 数据库设计

### 2.1 表结构概览

```
enterprise_accounts               # 企业用户扩展表
enterprise_departments            # 部门表（树形结构）
enterprise_apps                   # 应用扩展表
enterprise_app_permissions        # 应用授权表
enterprise_datasets               # 知识库扩展表
enterprise_documents              # 文档扩展表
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
    external_id VARCHAR(128),
    synced_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(account_id),
    CONSTRAINT enterprise_accounts_username_global UNIQUE (username)
);

CREATE INDEX idx_enterprise_accounts_username ON enterprise_accounts(username);
CREATE INDEX idx_enterprise_accounts_department ON enterprise_accounts(department_id);
CREATE INDEX idx_enterprise_accounts_classification ON enterprise_accounts(classification_level);
CREATE INDEX idx_enterprise_accounts_external_id ON enterprise_accounts(external_id);
```

**字段说明**:
- `username`: 全局唯一的用户名，企业唯一标识
- `department_id`: 所属部门ID
- `classification_level`: 密级（10=机密, 20=秘密, 30=内部, 40=非密）
- `status`: 账户状态（enabled/disabled）
- `external_id`: 外部系统用户ID（用于同步）
- `synced_at`: 最后同步时间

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
    external_id VARCHAR(128),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_enterprise_departments_tenant ON enterprise_departments(tenant_id);
CREATE INDEX idx_enterprise_departments_parent ON enterprise_departments(parent_id);
CREATE INDEX idx_enterprise_departments_path ON enterprise_departments(path);
CREATE INDEX idx_enterprise_departments_external_id ON enterprise_departments(external_id);
```

**字段说明**:
- `tenant_id`: 所属租户（部门按租户隔离）
- `parent_id`: 父部门ID（NULL表示根部门）
- `path`: 物化路径，如 `/1/4/7/` 用于快速查询子树
- `level`: 层级深度（根部门=0）
- `external_id`: 外部系统部门ID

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
CREATE INDEX idx_enterprise_apps_scope ON enterprise_apps(scope);
```

**字段说明**:
- `app_id`: 关联的Dify应用ID
- `scope`: 作用域（department/company/public/specified）
- `classification_level`: 应用密级

#### 2.2.4 enterprise_app_permissions（应用授权）

```sql
CREATE TABLE enterprise_app_permissions (
    id UUID PRIMARY KEY,
    enterprise_app_id UUID NOT NULL REFERENCES enterprise_apps(id) ON DELETE CASCADE,
    account_id UUID REFERENCES accounts(id) ON DELETE CASCADE,
    department_id UUID REFERENCES enterprise_departments(id) ON DELETE CASCADE,
    granted_by UUID NOT NULL REFERENCES accounts(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(enterprise_app_id, account_id, department_id)
);

CREATE INDEX idx_enterprise_app_permissions_app ON enterprise_app_permissions(enterprise_app_id);
CREATE INDEX idx_enterprise_app_permissions_account ON enterprise_app_permissions(account_id);
CREATE INDEX idx_enterprise_app_permissions_department ON enterprise_app_permissions(department_id);
```

**字段说明**:
- `enterprise_app_id`: 应用扩展ID
- `account_id`: 被授权用户ID（与department_id二选一）
- `department_id`: 被授权部门ID（与account_id二选一）
- `granted_by`: 授权人ID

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

CREATE INDEX idx_enterprise_datasets_classification ON enterprise_datasets(classification_level);
```

**字段说明**:
- `dataset_id`: 关联的Dify知识库ID
- `classification_level`: 知识库设置的基础密级
- `calculated_level`: 根据包含文档计算的实际密级（取最高值）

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

**字段说明**:
- `document_id`: 关联的Dify文档ID
- `classification_level`: 文档密级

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

CREATE INDEX idx_enterprise_classification_levels_tenant ON enterprise_classification_levels(tenant_id);

-- 默认数据（系统级）
INSERT INTO enterprise_classification_levels (id, tenant_id, code, name, level, sort_order) VALUES
('00000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-000000000001', 10, '机密', 4, 1),
('00000000-0000-0000-0000-000000000002', '00000000-0000-0000-0000-000000000001', 20, '秘密', 3, 2),
('00000000-0000-0000-0000-000000000003', '00000000-0000-0000-0000-000000000001', 30, '内部', 2, 3),
('00000000-0000-0000-0000-000000000004', '00000000-0000-0000-0000-000000000001', 40, '非密', 1, 4);
```

### 2.3 密级编码规范

| 编码 | 名称 | 级别 | 说明 |
|------|------|------|------|
| 10 | 机密 | 4 | 最高密级 |
| 20 | 秘密 | 3 | |
| 30 | 内部 | 2 | 默认值 |
| 40 | 非密 | 1 | 最低密级 |

预留编码：5、15、25、35、45-255 供未来扩展。

**规则**: 密级数值越小，密级越高。用户可以访问密级 >= 自己密级的应用/文档。

### 2.4 应用作用域类型

| scope | 说明 | 权限判断逻辑 |
|-------|------|-------------|
| `department` | 本部门 | 用户必须在应用创建者部门或其子部门中 |
| `company` | 全公司 | 不受部门限制 |
| `public` | 公开 | 不受部门和密级限制 |
| `specified` | 指定 | 仅通过 `enterprise_app_permissions` 显式授权的用户/部门可访问 |

### 2.5 ER 图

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
│   ├── classification_service.py
│   ├── sync_service.py
│   └── cache_service.py
├── controllers/
│   ├── __init__.py
│   ├── department.py
│   ├── account.py
│   ├── classification.py
│   └── sync.py
├── libs/
│   ├── __init__.py
│   └── permission_helper.py
├── errors/
│   ├── __init__.py
│   └── exceptions.py
├── middleware/
│   ├── __init__.py
│   └── permission_filter.py
└── migrations/
    └── versions/
        └── 2026_03_11_init_enterprise_extensions.py
```

### 3.2 核心服务

#### 3.2.1 PermissionService（权限服务）

```python
# api/extensions/enterprise/services/permission_service.py

from typing import Literal
from extensions.ext_redis import redis_client

PERMISSION_CACHE_KEY = "enterprise:perm:{account_id}:{resource_type}:{resource_id}"
PERMISSION_CACHE_TTL = 300  # 5分钟

ScopeType = Literal["department", "company", "public", "specified"]

class PermissionService:
    """权限判断核心服务"""

    @classmethod
    def can_access_app(
        cls,
        account_id: str,
        app_id: str,
        use_cache: bool = True
    ) -> bool:
        """
        判断用户是否可以访问应用

        Args:
            account_id: 用户ID
            app_id: 应用ID
            use_cache: 是否使用缓存

        Returns:
            bool: 是否可以访问
        """
        # 1. 检查缓存
        if use_cache:
            cached = cls._get_cached_permission(account_id, "app", app_id)
            if cached is not None:
                return cached

        # 2. 获取企业用户信息
        enterprise_account = EnterpriseAccount.get_by_account_id(account_id)
        if not enterprise_account:
            return False

        # 3. 获取用户在当前租户的角色
        account = Account.query.get(account_id)
        if not account or not account.current_tenant:
            return False

        # 4. owner/admin 不受限制
        if TenantAccountRole.is_privileged_role(account.current_role):
            result = True
        else:
            # 5. 检查账户状态
            if enterprise_account.status != "enabled":
                result = False
            else:
                # 6. 执行权限判断
                result = cls._check_app_permission(
                    enterprise_account, account, app_id
                )

        # 7. 写入缓存
        if use_cache:
            cls._set_cached_permission(account_id, "app", app_id, result)

        return result

    @classmethod
    def _check_app_permission(
        cls,
        enterprise_account: EnterpriseAccount,
        account: Account,
        app_id: str
    ) -> bool:
        """检查应用权限的核心逻辑"""

        # 获取应用扩展信息
        enterprise_app = EnterpriseApp.get_by_app_id(app_id)
        if not enterprise_app:
            # 未设置扩展信息，使用默认行为
            return True

        # 检查显式授权
        if cls._is_explicitly_granted(enterprise_account.id, enterprise_app.id):
            return True

        # 检查密级
        if enterprise_account.classification_level > enterprise_app.classification_level:
            return False

        # 检查作用域
        if enterprise_app.scope == "public":
            return True
        elif enterprise_app.scope == "company":
            return True
        elif enterprise_app.scope == "department":
            # 获取应用创建者的部门
            app_creator = cls._get_app_creator_department(app_id)
            if not app_creator:
                return True
            # 检查用户是否在创建者部门或子部门中
            return DepartmentService.is_in_department_or_subtree(
                enterprise_account.department_id,
                app_creator
            )
        elif enterprise_app.scope == "specified":
            # 仅显式授权可访问
            return False

        return True

    @classmethod
    def _is_explicitly_granted(
        cls,
        enterprise_account_id: str,
        enterprise_app_id: str
    ) -> bool:
        """检查是否有显式授权"""
        return EnterpriseAppPermission.query.filter(
            EnterpriseAppPermission.enterprise_app_id == enterprise_app_id,
            sa.or_(
                EnterpriseAppPermission.account_id == enterprise_account_id,
                EnterpriseAppPermission.department_id == EnterpriseAccount.query.get(
                    EnterpriseApp.query.get(enterprise_app_id).account_id
                ).department_id
            )
        ).first() is not None

    @classmethod
    def can_access_dataset(
        cls,
        account_id: str,
        dataset_id: str,
        use_cache: bool = True
    ) -> bool:
        """判断用户是否可以访问知识库"""
        # 类似 can_access_app 的逻辑
        pass

    @classmethod
    def filter_accessible_apps(
        cls,
        account_id: str,
        app_ids: list[str]
    ) -> list[str]:
        """过滤用户可访问的应用ID列表"""
        return [app_id for app_id in app_ids if cls.can_access_app(account_id, app_id)]

    @classmethod
    def invalidate_cache(
        cls,
        account_id: str,
        resource_type: str,
        resource_id: str
    ) -> None:
        """清除权限缓存"""
        cache_key = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        redis_client.delete(cache_key)

    @classmethod
    def _get_cached_permission(
        cls,
        account_id: str,
        resource_type: str,
        resource_id: str
    ) -> bool | None:
        """从缓存获取权限"""
        cache_key = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        cached = redis_client.get(cache_key)
        if cached is not None:
            return bool(int(cached))
        return None

    @classmethod
    def _set_cached_permission(
        cls,
        account_id: str,
        resource_type: str,
        resource_id: str,
        value: bool
    ) -> None:
        """设置权限缓存"""
        cache_key = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        redis_client.setex(cache_key, PERMISSION_CACHE_TTL, int(value))

    @classmethod
    def _get_app_creator_department(cls, app_id: str) -> str | None:
        """获取应用创建者的部门ID"""
        app = App.query.get(app_id)
        if not app:
            return None
        enterprise_account = EnterpriseAccount.get_by_account_id(app.created_by)
        return enterprise_account.department_id if enterprise_account else None
```

#### 3.2.2 DepartmentService（部门服务）

```python
# api/extensions/enterprise/services/department_service.py

class DepartmentService:
    """部门管理服务"""

    @classmethod
    def is_in_department_or_subtree(
        cls,
        user_department_id: str | None,
        target_department_id: str | None
    ) -> bool:
        """
        检查用户部门是否在目标部门或其子部门中

        Args:
            user_department_id: 用户部门ID
            target_department_id: 目标部门ID

        Returns:
            bool: 是否在部门或子部门中
        """
        if not user_department_id or not target_department_id:
            return False

        if user_department_id == target_department_id:
            return True

        # 使用物化路径快速查询
        target_dept = EnterpriseDepartment.query.get(target_department_id)
        user_dept = EnterpriseDepartment.query.get(user_department_id)

        if not target_dept or not user_dept:
            return False

        # 检查用户部门的path是否以目标部门path开头
        return user_dept.path.startswith(target_dept.path)

    @classmethod
    def get_subtree_departments(cls, department_id: str) -> list[EnterpriseDepartment]:
        """
        获取部门树（包括所有子部门）

        Args:
            department_id: 部门ID

        Returns:
            list[EnterpriseDepartment]: 部门列表
        """
        dept = EnterpriseDepartment.query.get(department_id)
        if not dept:
            return []

        # 使用物化路径查询所有子部门
        return EnterpriseDepartment.query.filter(
            EnterpriseDepartment.path.like(dept.path + "%")
        ).all()

    @classmethod
    def get_department_tree(cls, tenant_id: str) -> list[dict]:
        """
        获取完整的部门树结构

        Args:
            tenant_id: 租户ID

        Returns:
            list[dict]: 部门树
        """
        # 获取所有部门
        departments = EnterpriseDepartment.query.filter(
            EnterpriseDepartment.tenant_id == tenant_id
        ).order_by(EnterpriseDepartment.sort_order).all()

        # 构建树形结构
        dept_map = {dept.id: dept.to_dict() for dept in departments}
        tree = []

        for dept in departments:
            dept_dict = dept_map[dept.id]
            if dept.parent_id:
                parent = dept_map.get(dept.parent_id)
                if parent:
                    if "children" not in parent:
                        parent["children"] = []
                    parent["children"].append(dept_dict)
            else:
                tree.append(dept_dict)

        return tree

    @classmethod
    def create_department(
        cls,
        tenant_id: str,
        name: str,
        parent_id: str | None = None,
        external_id: str | None = None
    ) -> EnterpriseDepartment:
        """创建部门"""
        if parent_id:
            parent = EnterpriseDepartment.query.get(parent_id)
            if not parent:
                raise DepartmentNotFoundError(f"Parent department {parent_id} not found")
            level = parent.level + 1
            path = f"{parent.path}{parent_id}/"
        else:
            level = 0
            path = "/"

        dept = EnterpriseDepartment(
            tenant_id=tenant_id,
            name=name,
            parent_id=parent_id,
            path=path,
            level=level,
            external_id=external_id
        )
        db.session.add(dept)
        db.session.commit()

        return dept

    @classmethod
    def update_department(
        cls,
        department_id: str,
        name: str | None = None,
        parent_id: str | None = None
    ) -> EnterpriseDepartment:
        """更新部门"""
        dept = EnterpriseDepartment.query.get(department_id)
        if not dept:
            raise DepartmentNotFoundError(f"Department {department_id} not found")

        if name is not None:
            dept.name = name

        if parent_id is not None and parent_id != dept.parent_id:
            # 移动部门需要更新整个子树的path
            cls._move_department(dept, parent_id)

        db.session.commit()
        return dept

    @classmethod
    def _move_department(cls, dept: EnterpriseDepartment, new_parent_id: str | None) -> None:
        """移动部门及其所有子部门"""
        if new_parent_id:
            new_parent = EnterpriseDepartment.query.get(new_parent_id)
            if not new_parent:
                raise DepartmentNotFoundError(f"New parent department {new_parent_id} not found")
            new_path = f"{new_parent.path}{new_parent_id}/"
            new_level = new_parent.level + 1
        else:
            new_path = "/"
            new_level = 0

        old_path = dept.path
        dept.parent_id = new_parent_id
        dept.path = new_path
        dept.level = new_level

        # 更新所有子部门
        children = EnterpriseDepartment.query.filter(
            EnterpriseDepartment.path.like(old_path + "%")
        ).all()

        for child in children:
            if child.id != dept.id:
                relative_path = child.path[len(old_path):]
                child.path = new_path + relative_path
                child.level = new_level + child.path.count("/") - 1
```

#### 3.2.3 SyncService（同步服务）

```python
# api/extensions/enterprise/services/sync_service.py

from datetime import datetime
from typing import Any
import logging

logger = logging.getLogger(__name__)

class SyncService:
    """用户同步服务"""

    @classmethod
    def sync_user_from_external(
        cls,
        user_data: dict[str, Any],
        tenant_id: str
    ) -> EnterpriseAccount:
        """
        从外部系统同步用户信息

        Args:
            user_data: 用户数据，包含以下字段：
                - username: 用户名（必需）
                - email: 邮箱（必需）
                - name: 姓名（必需）
                - department_external_id: 部门外部ID（可选）
                - classification_level: 密级（可选，默认30）
                - status: 状态（可选，默认enabled）
                - external_id: 外部系统用户ID（可选）
            tenant_id: 租户ID

        Returns:
            EnterpriseAccount: 创建或更新的企业用户

        Raises:
            DuplicateUsernameError: 用户名已存在且属于不同账户
        """
        username = user_data.get("username")
        email = user_data.get("email")
        name = user_data.get("name")

        if not all([username, email, name]):
            raise ValueError("username, email, and name are required")

        # 1. 查找或创建Account
        account = Account.query.filter(Account.email == email).first()
        if not account:
            # 通过SSO或其他方式创建账户
            account = cls._create_account_for_sync(email, name)

        # 2. 检查用户名是否已被占用
        existing = EnterpriseAccount.query.filter(
            EnterpriseAccount.username == username
        ).first()
        if existing and existing.account_id != account.id:
            raise DuplicateUsernameError(f"Username {username} already exists")

        # 3. 查找部门
        department_id = None
        if user_data.get("department_external_id"):
            department = EnterpriseDepartment.query.filter(
                EnterpriseDepartment.external_id == user_data["department_external_id"],
                EnterpriseDepartment.tenant_id == tenant_id
            ).first()
            if department:
                department_id = department.id

        # 4. 创建或更新企业用户
        enterprise_account = EnterpriseAccount.query.filter(
            EnterpriseAccount.account_id == account.id
        ).first()

        if enterprise_account:
            # 更新现有用户
            enterprise_account.username = username
            enterprise_account.department_id = department_id
            enterprise_account.classification_level = user_data.get("classification_level", 30)
            enterprise_account.status = user_data.get("status", "enabled")
            enterprise_account.synced_at = datetime.utcnow()
        else:
            # 创建新用户
            enterprise_account = EnterpriseAccount(
                account_id=account.id,
                username=username,
                department_id=department_id,
                classification_level=user_data.get("classification_level", 30),
                status=user_data.get("status", "enabled"),
                external_id=user_data.get("external_id"),
                synced_at=datetime.utcnow()
            )
            db.session.add(enterprise_account)

        db.session.commit()
        return enterprise_account

    @classmethod
    def batch_sync_users(
        cls,
        users_data: list[dict[str, Any]],
        tenant_id: str
    ) -> dict[str, Any]:
        """
        批量同步用户

        Args:
            users_data: 用户数据列表
            tenant_id: 租户ID

        Returns:
            dict: 同步结果
                - success: 成功数量
                - failed: 失败数量
                - errors: 错误列表
        """
        success = 0
        failed = 0
        errors = []

        for user_data in users_data:
            try:
                cls.sync_user_from_external(user_data, tenant_id)
                success += 1
            except Exception as e:
                failed += 1
                errors.append({
                    "username": user_data.get("username", "unknown"),
                    "error": str(e)
                })
                logger.error(f"Failed to sync user {user_data.get('username')}: {e}")

        return {
            "success": success,
            "failed": failed,
            "errors": errors
        }

    @classmethod
    def _create_account_for_sync(cls, email: str, name: str) -> Account:
        """为同步创建账户"""
        # 这里需要根据实际的认证流程来创建账户
        # 可能涉及发送欢迎邮件等
        account = Account(
            email=email,
            name=name,
            status="active"
        )
        db.session.add(account)
        db.session.commit()
        return account
```

### 3.3 API 端点

```
# 部门管理
GET    /console/api/enterprise/departments              # 获取部门列表
POST   /console/api/enterprise/departments              # 创建部门
GET    /console/api/enterprise/departments/tree         # 获取部门树
GET    /console/api/enterprise/departments/:id          # 获取部门详情
PUT    /console/api/enterprise/departments/:id          # 更新部门
DELETE /console/api/enterprise/departments/:id          # 删除部门

# 企业用户管理
GET    /console/api/enterprise/accounts                 # 获取企业用户列表
GET    /console/api/enterprise/accounts/:id             # 获取企业用户详情
PUT    /console/api/enterprise/accounts/:id             # 更新企业用户信息

# 密级管理
GET    /console/api/enterprise/classifications          # 获取密级配置
POST   /console/api/enterprise/classifications          # 创建密级配置
PUT    /console/api/enterprise/classifications/:id      # 更新密级配置
DELETE /console/api/enterprise/classifications/:id      # 删除密级配置
POST   /console/api/enterprise/classifications/init     # 初始化默认密级

# 应用授权
POST   /console/api/enterprise/apps/:app_id/grant       # 授权应用访问
DELETE /console/api/enterprise/apps/:app_id/revoke/:permission_id  # 撤销应用访问
GET    /console/api/enterprise/apps/:app_id/permissions # 获取应用授权列表

# 用户同步
POST   /console/api/enterprise/sync/users               # 同步用户（Webhook）
POST   /console/api/enterprise/sync/users/batch         # 批量同步用户
GET    /console/api/enterprise/sync/status              # 获取同步状态
```

### 3.4 错误处理

```python
# api/extensions/enterprise/errors/exceptions.py

class EnterpriseError(Exception):
    """企业权限扩展基础异常"""
    code = "enterprise_error"
    http_status = 500

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details
        }


class AccountNotFoundError(EnterpriseError):
    """企业用户不存在"""
    code = "account_not_found"
    http_status = 404


class DuplicateUsernameError(EnterpriseError):
    """用户名重复"""
    code = "duplicate_username"
    http_status = 409


class PermissionDeniedError(EnterpriseError):
    """权限不足"""
    code = "permission_denied"
    http_status = 403


class InvalidClassificationLevelError(EnterpriseError):
    """无效的密级"""
    code = "invalid_classification_level"
    http_status = 400


class DepartmentNotFoundError(EnterpriseError):
    """部门不存在"""
    code = "department_not_found"
    http_status = 404


class InvalidDepartmentMoveError(EnterpriseError):
    """无效的部门移动（如移动到自己的子部门）"""
    code = "invalid_department_move"
    http_status = 400
```

### 3.5 装饰器

```python
# api/extensions/enterprise/libs/decorators.py

from functools import wraps
from flask import request
from werkzeug.exceptions import Forbidden

def check_app_permission(permission_type: str = "access"):
    """
    应用访问权限检查装饰器

    Args:
        permission_type: 权限类型 (access/edit/delete)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from extensions.enterprise.services.permission_service import PermissionService
            from libs.login import current_user

            app_id = kwargs.get('app_id') or request.view_args.get('app_id')
            if not app_id:
                raise Forbidden("App ID is required")

            if not PermissionService.can_access_app(current_user.id, app_id):
                raise Forbidden("You don't have permission to access this app")

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def check_dataset_permission(permission_type: str = "access"):
    """知识库访问权限检查装饰器"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from extensions.enterprise.services.permission_service import PermissionService
            from libs.login import current_user

            dataset_id = kwargs.get('dataset_id') or request.view_args.get('dataset_id')
            if not dataset_id:
                raise Forbidden("Dataset ID is required")

            if not PermissionService.can_access_dataset(current_user.id, dataset_id):
                raise Forbidden("You don't have permission to access this dataset")

            return f(*args, **kwargs)
        return decorated_function
    return decorator
```

---

## 4. 前端架构

### 4.1 目录结构

```
web/extensions/enterprise/
├── components/
│   ├── department-tree-selector/
│   │   ├── index.tsx
│   │   ├── DepartmentTree.tsx
│   │   └── TreeNode.tsx
│   ├── classification-selector/
│   │   ├── index.tsx
│   │   └── ClassificationBadge.tsx
│   ├── permission-config/
│   │   ├── index.tsx
│   │   ├── AppPermissionForm.tsx
│   │   └── PermissionList.tsx
│   └── account-status-badge/
│       └── index.tsx
├── hooks/
│   ├── useEnterpriseAccount.ts
│   ├── useDepartmentTree.ts
│   ├── useAppPermissions.ts
│   ├── useDatasetPermissions.ts
│   └── useClassificationLevels.ts
├── services/
│   ├── enterprise.ts
│   ├── department.ts
│   ├── classification.ts
│   └── sync.ts
├── types/
│   ├── enterprise.ts
│   ├── department.ts
│   └── classification.ts
├── utils/
│   ├── permission-filter.ts
│   └── classification-compare.ts
├── i18n/
│   └── zh-CN/
│       ├── enterprise.ts
│       ├── department.ts
│       └── classification.ts
└── pages/
    ├── departments/
    │   └── index.tsx
    ├── accounts/
    │   └── index.tsx
    └── classifications/
        └── index.tsx
```

### 4.2 类型定义

```typescript
// web/extensions/enterprise/types/enterprise.ts

export type ClassificationLevel = 10 | 20 | 30 | 40

export interface ClassificationLevelConfig {
  code: ClassificationLevel
  name: string
  level: number
  sort_order: number
  enabled: boolean
  color: string
}

export interface EnterpriseAccount {
  id: string
  account_id: string
  username: string
  department_id?: string
  classification_level: ClassificationLevel
  status: 'enabled' | 'disabled'
  external_id?: string
  synced_at?: string
  created_at: string
  updated_at: string

  // 关联数据
  account?: {
    id: string
    name: string
    email: string
  }
  department?: Department
}

export type AppScope = 'department' | 'company' | 'public' | 'specified'

export interface EnterpriseApp {
  id: string
  app_id: string
  scope: AppScope
  classification_level: ClassificationLevel
  created_at: string
  updated_at: string
}

export interface EnterpriseAppPermission {
  id: string
  enterprise_app_id: string
  account_id?: string
  department_id?: string
  granted_by: string
  created_at: string
}

// web/extensions/enterprise/types/department.ts

export interface Department {
  id: string
  tenant_id: string
  parent_id?: string
  name: string
  path: string
  level: number
  sort_order: number
  external_id?: string
  children?: Department[]
}
```

### 4.3 核心 Hooks

```typescript
// web/extensions/enterprise/hooks/useAppPermissions.ts

import { useMemo } from 'react'
import { useEnterpriseStore } from '../stores/enterprise'
import type { App } from '@/types/app'

interface UseAppPermissionsResult {
  filterAccessibleApps: (apps: App[]) => App[]
  canAccessApp: (appId: string) => boolean
}

export function useAppPermissions(): UseAppPermissionsResult {
  const { currentAccount, permissions } = useEnterpriseStore()

  const canAccessApp = (appId: string): boolean => {
    // 如果是owner/admin，总是可以访问
    if (currentAccount?.role === 'owner' || currentAccount?.role === 'admin') {
      return true
    }

    // 检查缓存的权限
    return permissions.apps[appId] ?? false
  }

  const filterAccessibleApps = (apps: App[]): App[] => {
    return apps.filter(app => canAccessApp(app.id))
  }

  return {
    filterAccessibleApps,
    canAccessApp
  }
}

// web/extensions/enterprise/hooks/useDepartmentTree.ts

import { useState, useCallback } from 'react'
import { departmentService } from '../services/department'
import type { Department } from '../types/department'

interface UseDepartmentTreeResult {
  tree: Department[] | null
  loading: boolean
  error: string | null
  refresh: () => Promise<void>
  addDepartment: (parentId: string | null, name: string) => Promise<void>
  updateDepartment: (id: string, name: string) => Promise<void>
  deleteDepartment: (id: string) => Promise<void>
  moveDepartment: (id: string, newParentId: string | null) => Promise<void>
}

export function useDepartmentTree(tenantId: string): UseDepartmentTreeResult {
  const [tree, setTree] = useState<Department[] | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await departmentService.getTree(tenantId)
      setTree(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unknown error')
    } finally {
      setLoading(false)
    }
  }, [tenantId])

  const addDepartment = useCallback(async (parentId: string | null, name: string) => {
    await departmentService.create(tenantId, { name, parent_id: parentId })
    await refresh()
  }, [tenantId, refresh])

  const updateDepartment = useCallback(async (id: string, name: string) => {
    await departmentService.update(id, { name })
    await refresh()
  }, [refresh])

  const deleteDepartment = useCallback(async (id: string) => {
    await departmentService.delete(id)
    await refresh()
  }, [refresh])

  const moveDepartment = useCallback(async (id: string, newParentId: string | null) => {
    await departmentService.update(id, { parent_id: newParentId })
    await refresh()
  }, [refresh])

  return {
    tree,
    loading,
    error,
    refresh,
    addDepartment,
    updateDepartment,
    deleteDepartment,
    moveDepartment
  }
}
```

### 4.4 核心组件

```typescript
// web/extensions/enterprise/components/classification-selector/index.tsx

import React from 'react'
import { Select } from '@/components/ui/select'
import { useClassificationLevels } from '../hooks/useClassificationLevels'
import type { ClassificationLevel } from '../types/enterprise'
import { classificationBadgeColors } from '../utils/classification-compare'

interface ClassificationSelectorProps {
  value: ClassificationLevel
  onChange: (value: ClassificationLevel) => void
  disabled?: boolean
}

export const ClassificationSelector: React.FC<ClassificationSelectorProps> = ({
  value,
  onChange,
  disabled = false
}) => {
  const { levels, loading } = useClassificationLevels()

  return (
    <Select
      value={value}
      onChange={onChange}
      disabled={disabled}
      loading={loading}
      options={levels.map(level => ({
        label: (
          <div className="flex items-center gap-2">
            <span
              className="w-3 h-3 rounded-full"
              style={{ backgroundColor: classificationBadgeColors[level.code] }}
            />
            {level.name}
          </div>
        ),
        value: level.code
      }))}
    />
  )
}

// web/extensions/enterprise/components/department-tree-selector/index.tsx

import React, { useState } from 'react'
import { ChevronRight, ChevronDown } from 'lucide-react'
import type { Department } from '../types/department'

interface TreeNodeProps {
  node: Department
  level: number
  selectedId?: string
  onSelect: (dept: Department) => void
}

const TreeNode: React.FC<TreeNodeProps> = ({ node, level, selectedId, onSelect }) => {
  const [expanded, setExpanded] = useState(level < 1)

  const hasChildren = node.children && node.children.length > 0

  return (
    <div>
      <div
        className={`flex items-center gap-1 py-1 px-2 cursor-pointer hover:bg-gray-100 rounded ${
          selectedId === node.id ? 'bg-blue-50' : ''
        }`}
        style={{ paddingLeft: `${level * 16 + 8}px` }}
        onClick={() => onSelect(node)}
      >
        {hasChildren && (
          <button
            className="p-0 hover:bg-gray-200 rounded"
            onClick={(e) => {
              e.stopPropagation()
              setExpanded(!expanded)
            }}
          >
            {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
        )}
        <span className="flex-1">{node.name}</span>
      </div>
      {expanded && hasChildren && node.children?.map(child => (
        <TreeNode
          key={child.id}
          node={child}
          level={level + 1}
          selectedId={selectedId}
          onSelect={onSelect}
        />
      ))}
    </div>
  )
}

interface DepartmentTreeSelectorProps {
  tree: Department[]
  value?: string
  onChange: (dept: Department) => void
  placeholder?: string
}

export const DepartmentTreeSelector: React.FC<DepartmentTreeSelectorProps> = ({
  tree,
  value,
  onChange,
  placeholder = '请选择部门'
}) => {
  const [isOpen, setIsOpen] = useState(false)
  const selectedDept = value ? findDepartmentById(tree, value) : undefined

  return (
    <div className="relative">
      <button
        className="w-full text-left px-3 py-2 border rounded hover:bg-gray-50"
        onClick={() => setIsOpen(!isOpen)}
      >
        {selectedDept?.name || placeholder}
      </button>
      {isOpen && (
        <div className="absolute z-10 w-full mt-1 bg-white border rounded shadow-lg max-h-64 overflow-auto">
          {tree.map(node => (
            <TreeNode
              key={node.id}
              node={node}
              level={0}
              selectedId={value}
              onSelect={(dept) => {
                onChange(dept)
                setIsOpen(false)
              }}
            />
          ))}
        </div>
      )}
    </div>
  )
}

function findDepartmentById(tree: Department[], id: string): Department | undefined {
  for (const node of tree) {
    if (node.id === id) return node
    if (node.children) {
      const found = findDepartmentById(node.children, id)
      if (found) return found
    }
  }
  return undefined
}
```

### 4.5 工具函数

```typescript
// web/extensions/enterprise/utils/classification-compare.ts

export const classificationBadgeColors: Record<number, string> = {
  10: '#dc2626',  // 机密 - 红色
  20: '#ea580c',  // 秘密 - 橙色
  30: '#2563eb',  // 内部 - 蓝色
  40: '#6b7280'   // 非密 - 灰色
}

export function canAccessByClassification(
  userLevel: number,
  resourceLevel: number
): boolean {
  // 密级数值越小，密级越高
  // 用户可以访问密级 >= 自己密级的资源
  return userLevel <= resourceLevel
}

export function getClassificationLabel(level: number): string {
  const labels: Record<number, string> = {
    10: '机密',
    20: '秘密',
    30: '内部',
    40: '非密'
  }
  return labels[level] || '未知'
}

// web/extensions/enterprise/utils/permission-filter.ts

import type { App, Dataset } from '@/types'
import type { EnterpriseAccount } from '../types/enterprise'

export function filterAppsByPermissions(
  apps: App[],
  account: EnterpriseAccount
): App[] {
  if (account.role === 'owner' || account.role === 'admin') {
    return apps
  }

  return apps.filter(app => {
    const enterpriseApp = app.enterprise_extension
    if (!enterpriseApp) return true

    // 检查密级
    if (!canAccessByClassification(account.classification_level, enterpriseApp.classification_level)) {
      return false
    }

    // 检查作用域
    if (enterpriseApp.scope === 'public') return true
    if (enterpriseApp.scope === 'company') return true
    if (enterpriseApp.scope === 'department') {
      // 检查部门
      return isInDepartmentOrSubtree(account.department_id, app.created_by_department)
    }
    if (enterpriseApp.scope === 'specified') {
      // 检查显式授权
      return app.permissions?.some(p =>
        p.account_id === account.id ||
        p.department_id === account.department_id
      )
    }

    return false
  })
}
```

---

## 5. 权限判断逻辑

### 5.1 应用访问权限决策树

```
┌─────────────────────────────────────────────────────────────┐
│                    用户访问应用                               │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
                ┌───────────────────────┐
                │  检查Redis缓存         │
                └───────────────────────┘
                      │         │
                 命中 │         │ 未命中
                      ▼         ▼
              ┌──────────┐  ┌───────────────────────┐
              │返回缓存值 │  │ 获取企业用户信息        │
              └──────────┘  └───────────────────────┘
                                   │
                                   ▼
                          ┌───────────────────────┐
                          │ 角色是owner/admin?    │
                          └───────────────────────┘
                               │         │
                             是│         │否
                               ▼         ▼
                        ┌──────────┐  ┌───────────────────────┐
                        │允许访问   │  │ 检查账户状态          │
                        └──────────┘  └───────────────────────┘
                                             │
                                    enabled │        │ disabled
                                             ▼        ▼
                                      ┌──────────┐ ┌──────────┐
                                      │继续检查   │ │拒绝访问   │
                                      └──────────┘ └──────────┘
                                             │
                                             ▼
                                  ┌───────────────────────┐
                                  │ 检查显式授权           │
                                  └───────────────────────┘
                                       │         │
                                    有 │         │ 无
                                       ▼         ▼
                                ┌──────────┐ ┌───────────────────────┐
                                │允许访问   │ │ 检查密级              │
                                └──────────┘ └───────────────────────┘
                                                    │
                                           用户 >= 应用 │        │ 用户 < 应用
                                                    ▼        ▼
                                             ┌──────────┐ ┌──────────┐
                                             │继续检查   │ │拒绝访问   │
                                             └──────────┘ └──────────┘
                                                    │
                                                    ▼
                                         ┌───────────────────────┐
                                         │ 检查应用作用域          │
                                         └───────────────────────┘
                                                    │
        ┌──────────┬──────────┬──────────┬──────────┤
        ▼          ▼          ▼          ▼          ▼
    public   company   department  specified  (其他)
        │          │          │          │
        ▼          ▼          ▼          ▼
    ┌──────────┐┌──────────┐┌──────────┐┌──────────┐
    │允许访问  ││允许访问  ││检查部门  ││拒绝访问  │
    └──────────┘└──────────┘└──────────┘└──────────┘
                                       │
                              同部门/子部门 │        │ 否
                                       ▼        ▼
                                ┌──────────┐ ┌──────────┐
                                │允许访问  │ │拒绝访问  │
                                └──────────┘ └──────────┘
```

### 5.2 知识库访问权限

结合 Dify 原有的 `permission` 字段和新的密级权限：

```python
def can_access_dataset(account_id: str, dataset_id: str) -> bool:
    """判断用户是否可以访问知识库"""
    account = Account.query.get(account_id)
    dataset = Dataset.query.get(dataset_id)

    # 1. owner/admin 不受限制
    if TenantAccountRole.is_privileged_role(account.current_role):
        return True

    # 2. 检查 Dify 原有权限
    if dataset.permission == 'only_me':
        if account.id != dataset.created_by:
            return False
    elif dataset.permission == 'partial_members':
        # 检查是否在授权列表中
        if not is_authorized_dataset_member(dataset.id, account.id):
            return False

    # 3. 检查企业权限
    enterprise_account = EnterpriseAccount.get_by_account_id(account_id)
    enterprise_dataset = EnterpriseDataset.get_by_dataset_id(dataset_id)

    if enterprise_account and enterprise_dataset:
        # 检查账户状态
        if enterprise_account.status != 'enabled':
            return False

        # 检查密级
        if enterprise_account.classification_level > enterprise_dataset.calculated_level:
            return False

    return True
```

### 5.3 权限矩阵示例

| 用户角色 | 用户部门 | 用户密级 | 应用作用域 | 应用密级 | 额外授权 | 结果 | 原因 |
|----------|----------|----------|------------|----------|----------|------|------|
| admin | 研发部 | 30 | department | 10 | 无 | ✅ | 管理员不受限制 |
| normal | 研发部 | 30 | department | 30 | 无 | ✅ | 同部门，密级满足 |
| normal | 市场部 | 30 | department | 30 | 无 | ❌ | 不同部门 |
| normal | 市场部 | 30 | department | 30 | 有 | ✅ | 显式授权 |
| normal | 研发部 | 40 | company | 10 | 无 | ❌ | 密级不足 |
| normal | 研发部 | 20 | company | 30 | 无 | ✅ | 密级满足 |
| normal | 研发部 | 30 | public | 10 | 无 | ✅ | 公开应用 |
| normal | 研发部 | 30 | specified | 30 | 无 | ❌ | 无授权 |
| disabled | 研发部 | 30 | department | 30 | 无 | ❌ | 账户停用 |

---

## 6. 与 Dify 原有系统的关系

### 6.1 角色系统（不修改）

保留 Dify 原有角色：`owner`、`admin`、`editor`、`normal`、`dataset_operator`。

**权限优先级**：
1. owner/admin：不受企业权限限制
2. editor/normal/dataset_operator：受企业权限限制

### 6.2 集成方式

- 通过 `account_id` 外键关联 `accounts` 表
- 通过 `app_id` 外键关联 `apps` 表
- 通过 `dataset_id` 外键关联 `datasets` 表
- 通过 `document_id` 外键关联 `documents` 表

### 6.3 升级兼容

- 所有扩展表使用 `ON DELETE CASCADE`，删除主表记录时自动清理
- 通过唯一索引确保关联关系的一致性
- 卸载时删除扩展表即可，不影响原有功能

### 6.4 数据迁移策略

```python
# 首次部署时的迁移脚本
def upgrade():
    # 1. 创建扩展表
    create_enterprise_tables()

    # 2. 插入默认密级配置
    insert_default_classification_levels()

    # 3. 为现有应用创建默认扩展记录
    for app in App.query.all():
        enterprise_app = EnterpriseApp(
            app_id=app.id,
            scope='department',
            classification_level=30
        )
        db.session.add(enterprise_app)

    # 4. 为现有知识库创建默认扩展记录
    for dataset in Dataset.query.all():
        enterprise_dataset = EnterpriseDataset(
            dataset_id=dataset.id,
            classification_level=30,
            calculated_level=30
        )
        db.session.add(enterprise_dataset)

    db.session.commit()
```

---

## 7. 性能优化

| 优化点 | 方案 | 预期效果 |
|--------|------|----------|
| 权限判断 | Redis缓存（TTL=5分钟） | 减少90%以上数据库查询 |
| 部门树查询 | 物化路径 + 索引 | O(1)复杂度判断子部门关系 |
| 密级比较 | 整数直接比较 | O(1)复杂度 |
| 用户同步 | 异步队列 + 批量处理 | 支持大批量同步 |
| 应用列表过滤 | 批量预取 + 缓存 | 减少N+1查询 |

### 7.1 缓存策略

```python
# 缓存键设计
PERMISSION_CACHE_KEY = "enterprise:perm:{account_id}:{resource_type}:{resource_id}"
DEPARTMENT_CACHE_KEY = "enterprise:dept:{tenant_id}:tree"
CLASSIFICATION_CACHE_KEY = "enterprise:class:{tenant_id}"

# 缓存失效
# 1. 用户信息变更时清除其权限缓存
# 2. 应用/知识库密级变更时清除相关缓存
# 3. 部门结构变更时清除部门树缓存
```

### 7.2 批量查询优化

```python
# 批量检查应用权限
def batch_check_app_permissions(
    account_id: str,
    app_ids: list[str]
) -> dict[str, bool]:
    """批量检查应用权限，减少数据库查询"""

    # 获取用户信息（一次查询）
    enterprise_account = EnterpriseAccount.get_by_account_id(account_id)
    if not enterprise_account:
        return {app_id: False for app_id in app_ids}

    # 批量获取应用扩展信息（一次查询）
    enterprise_apps = EnterpriseApp.query.filter(
        EnterpriseApp.app_id.in_(app_ids)
    ).all()
    app_map = {ea.app_id: ea for ea in enterprise_apps}

    # 批量检查授权（一次查询）
    permissions = EnterpriseAppPermission.query.filter(
        EnterpriseAppPermission.enterprise_app_id.in_([ea.id for ea in enterprise_apps])
    ).all()

    # 构建结果
    results = {}
    for app_id in app_ids:
        results[app_id] = _check_single_app_permission(
            enterprise_account, app_map.get(app_id), permissions
        )

    return results
```

---

## 8. 测试策略

### 8.1 单元测试

```python
# api/tests/unit_tests/extensions/enterprise/test_permission_service.py

import pytest
from extensions.enterprise.services.permission_service import PermissionService
from extensions.enterprise.models import (
    EnterpriseAccount, EnterpriseDepartment,
    EnterpriseApp, EnterpriseAppPermission
)
from models.account import Account, TenantAccountRole

class TestPermissionService:
    """权限服务单元测试"""

    def test_admin_can_access_any_app(self, db):
        """管理员可以访问任何应用"""
        # Arrange
        admin_account = self._create_account(role=TenantAccountRole.ADMIN)
        app = self._create_app()
        self._create_enterprise_app(app.id, scope='specified', classification_level=10)

        # Act
        result = PermissionService.can_access_app(admin_account.id, app.id, use_cache=False)

        # Assert
        assert result is True

    def test_user_with_higher_classification_can_access(self, db):
        """高密级用户可以访问低密级应用"""
        # Arrange
        user_account = self._create_account(role=TenantAccountRole.NORMAL)
        user = self._create_enterprise_user(
            user_account.id,
            classification_level=10  # 机密
        )
        app = self._create_app()
        self._create_enterprise_app(
            app.id,
            scope='company',
            classification_level=30  # 内部
        )

        # Act
        result = PermissionService.can_access_app(user_account.id, app.id, use_cache=False)

        # Assert
        assert result is True

    def test_user_with_lower_classification_cannot_access(self, db):
        """低密级用户不能访问高密级应用"""
        # Arrange
        user_account = self._create_account(role=TenantAccountRole.NORMAL)
        user = self._create_enterprise_user(
            user_account.id,
            classification_level=40  # 非密
        )
        app = self._create_app()
        self._create_enterprise_app(
            app.id,
            scope='company',
            classification_level=10  # 机密
        )

        # Act
        result = PermissionService.can_access_app(user_account.id, app.id, use_cache=False)

        # Assert
        assert result is False

    def test_department_scope_restriction(self, db):
        """部门作用域限制测试"""
        # Arrange
        dept1 = self._create_department("研发部")
        dept2 = self._create_department("市场部")

        user_account = self._create_account(role=TenantAccountRole.NORMAL)
        user = self._create_enterprise_user(user_account.id, department_id=dept1.id)

        app = self._create_app(created_by=self._create_account_in_dept(dept1.id).id)
        self._create_enterprise_app(app.id, scope='department', classification_level=30)

        # Act
        result = PermissionService.can_access_app(user_account.id, app.id, use_cache=False)

        # Assert
        assert result is True  # 同部门

        # 修改用户到不同部门
        user.department_id = dept2.id
        db.session.commit()

        result = PermissionService.can_access_app(user_account.id, app.id, use_cache=False)
        assert result is False  # 不同部门

    def test_explicit_permission_grant(self, db):
        """显式授权可以绕过限制"""
        # Arrange
        dept1 = self._create_department("研发部")
        dept2 = self._create_department("市场部")

        user_account = self._create_account(role=TenantAccountRole.NORMAL)
        user = self._create_enterprise_user(user_account.id, department_id=dept2.id)

        app = self._create_app(created_by=self._create_account_in_dept(dept1.id).id)
        enterprise_app = self._create_enterprise_app(
            app.id,
            scope='specified',
            classification_level=10
        )

        # 添加显式授权
        permission = EnterpriseAppPermission(
            enterprise_app_id=enterprise_app.id,
            account_id=user_account.id,
            granted_by=user_account.id
        )
        db.session.add(permission)
        db.session.commit()

        # Act
        result = PermissionService.can_access_app(user_account.id, app.id, use_cache=False)

        # Assert
        assert result is True

    def test_disabled_user_cannot_access(self, db):
        """停用用户不能访问任何应用"""
        # Arrange
        user_account = self._create_account(role=TenantAccountRole.NORMAL)
        user = self._create_enterprise_user(
            user_account.id,
            status='disabled'
        )

        app = self._create_app()
        self._create_enterprise_app(app.id, scope='company', classification_level=40)

        # Act
        result = PermissionService.can_access_app(user_account.id, app.id, use_cache=False)

        # Assert
        assert result is False

    def test_permission_cache(self, db, redis_mock):
        """权限缓存测试"""
        # Arrange
        user_account = self._create_account(role=TenantAccountRole.NORMAL)
        user = self._create_enterprise_user(user_account.id)
        app = self._create_app()
        self._create_enterprise_app(app.id, scope='company', classification_level=30)

        # Act - 第一次调用，查询数据库
        result1 = PermissionService.can_access_app(user_account.id, app.id, use_cache=True)

        # Act - 第二次调用，使用缓存
        result2 = PermissionService.can_access_app(user_account.id, app.id, use_cache=True)

        # Assert
        assert result1 is True
        assert result2 is True
        # 验证只查询了一次数据库
        # （这里需要mock数据库查询来验证）

    def _create_account(self, role=TenantAccountRole.NORMAL):
        """创建测试账户"""
        account = Account(
            email=f"test_{uuid.uuid4()}@example.com",
            name="Test User"
        )
        db.session.add(account)
        db.session.flush()
        return account

    def _create_enterprise_user(self, account_id, **kwargs):
        """创建企业用户"""
        defaults = {
            'classification_level': 30,
            'status': 'enabled'
        }
        defaults.update(kwargs)

        user = EnterpriseAccount(
            account_id=account_id,
            username=f"user_{uuid.uuid4()}",
            **defaults
        )
        db.session.add(user)
        db.session.commit()
        return user

    # ... 其他辅助方法
```

### 8.2 集成测试

```python
# api/tests/integration_tests/extensions/enterprise/test_sync_integration.py

import pytest
from extensions.enterprise.services.sync_service import SyncService

class TestSyncIntegration:
    """同步服务集成测试"""

    def test_webhook_sync_creates_new_user(self, client, db):
        """Webhook同步创建新用户"""
        # Arrange
        payload = {
            "username": "zhangsan",
            "email": "zhangsan@example.com",
            "name": "张三",
            "department_external_id": "DEPT001",
            "classification_level": 30,
            "status": "enabled"
        }

        # Act
        response = client.post('/console/api/enterprise/sync/users', json=payload)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data['username'] == 'zhangsan'

        # 验证数据库
        account = Account.query.filter(Account.email == 'zhangsan@example.com').first()
        assert account is not None

        enterprise_account = EnterpriseAccount.query.filter(
            EnterpriseAccount.account_id == account.id
        ).first()
        assert enterprise_account is not None
        assert enterprise_account.username == 'zhangsan'

    def test_batch_sync_users(self, client, db):
        """批量同步用户"""
        # Arrange
        payload = {
            "users": [
                {
                    "username": "user1",
                    "email": "user1@example.com",
                    "name": "用户1",
                    "classification_level": 30
                },
                {
                    "username": "user2",
                    "email": "user2@example.com",
                    "name": "用户2",
                    "classification_level": 20
                }
            ]
        }

        # Act
        response = client.post('/console/api/enterprise/sync/users/batch', json=payload)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data['success'] == 2
        assert data['failed'] == 0
```

### 8.3 前端测试

```typescript
// web/extensions/enterprise/hooks/__tests__/useAppPermissions.test.ts

import { renderHook, act } from '@testing-library/react'
import { useAppPermissions } from '../useAppPermissions'
import { enterpriseStore } from '../../stores/enterprise'

describe('useAppPermissions', () => {
  it('should allow admin to access any app', () => {
    // Arrange
    enterpriseStore.setCurrentAccount({
      id: '1',
      role: 'admin',
      classification_level: 30
    })

    // Act
    const { result } = renderHook(() => useAppPermissions())

    // Assert
    expect(result.current.canAccessApp('any-app-id')).toBe(true)
  })

  it('should filter apps by classification level', () => {
    // Arrange
    enterpriseStore.setCurrentAccount({
      id: '1',
      role: 'normal',
      classification_level: 40  // 非密
    })
    enterpriseStore.setPermissions({
      apps: {
        'app-1': true,   // 40级，可访问
        'app-2': false   // 10级，不可访问
      }
    })

    const apps = [
      { id: 'app-1', name: 'App 1' },
      { id: 'app-2', name: 'App 2' }
    ]

    // Act
    const { result } = renderHook(() => useAppPermissions())
    const filtered = result.current.filterAccessibleApps(apps)

    // Assert
    expect(filtered).toHaveLength(1)
    expect(filtered[0].id).toBe('app-1')
  })
})
```

---

## 9. 部署流程

### 9.1 数据库迁移

```bash
# 1. 运行迁移脚本
cd api
uv run alembic upgrade head

# 2. 验证表创建
uv run python -c "
from extensions.enterprise.models import (
    EnterpriseAccount, EnterpriseDepartment,
    EnterpriseApp, EnterpriseDataset
)
print('Enterprise models loaded successfully')
"
```

### 9.2 初始化配置

```bash
# 1. 创建默认密级配置
curl -X POST http://localhost/console/api/enterprise/classifications/init \
  -H "Authorization: Bearer $TOKEN"

# 2. 创建根部门
curl -X POST http://localhost/console/api/enterprise/departments \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "总公司",
    "external_id": "ROOT"
  }'
```

### 9.3 配置外部同步

```bash
# 配置定时同步任务（通过系统配置）
# 间隔: 每小时
# Webhook URL: https://your-domain/console/api/enterprise/sync/users
```

### 9.4 验证部署

```bash
# 1. 检查API端点
curl http://localhost/console/api/enterprise/classifications \
  -H "Authorization: Bearer $TOKEN"

# 2. 检查权限缓存
redis-cli KEYS "enterprise:perm:*"

# 3. 运行测试套件
cd api
uv run pytest tests/unit_tests/extensions/enterprise/
```

---

## 10. 风险与缓解

| 风险 | 影响 | 概率 | 缓解措施 |
|------|------|------|----------|
| 数据库迁移失败 | 高 | 低 | 提供回滚脚本，先在测试环境验证，使用事务 |
| 性能影响 | 中 | 低 | 添加索引，使用缓存，异步处理 |
| 与 Dify 升级冲突 | 中 | 低 | 使用独立目录，不修改原有代码，通过外键关联 |
| 权限判断错误 | 高 | 低 | 充分测试，代码审查，使用类型检查 |
| 缓存一致性问题 | 中 | 中 | 设置合理TTL，变更时主动清除缓存 |
| 用户同步冲突 | 中 | 中 | 使用external_id去重，记录同步日志 |
| 部门树移动异常 | 低 | 低 | 验证目标部门不是子孙部门 |

---

## 11. 后续步骤

1. ✅ 完成设计文档
2. ⏳ 调用 `writing-plans` 技能创建详细实施计划
3. ⏳ 实施数据库迁移
4. ⏳ 实现后端服务层
5. ⏳ 实现API端点
6. ⏳ 实现前端组件和页面
7. ⏳ 编写单元测试和集成测试
8. ⏳ 部署测试环境验证
9. ⏳ 生产环境灰度发布

---

## 附录

### A. API 响应格式

#### 成功响应

```json
{
  "result": "success",
  "data": {
    "id": "uuid",
    "username": "zhangsan",
    ...
  }
}
```

#### 错误响应

```json
{
  "code": "duplicate_username",
  "message": "用户名已存在",
  "details": {
    "field": "username",
    "value": "zhangsan"
  }
}
```

### B. 变更记录

| 日期 | 版本 | 变更内容 |
|------|------|----------|
| 2026-03-11 | 2.0 | 完善设计，添加用户同步、权限缓存等 |
| 2026-03-11 | 1.0 | 初始设计（基于现有文档） |

### C. 参考文档

- Dify 官方文档: https://docs.dify.ai/
- SQLAlchemy 文档: https://docs.sqlalchemy.org/
- Flask 文档: https://flask.palletsprojects.com/
