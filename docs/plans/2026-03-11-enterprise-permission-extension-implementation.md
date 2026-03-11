# 企业权限扩展实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在不影响Dify版本升级的前提下，实现企业级权限扩展功能，包括部门管理、密级管理、用户同步和基于部门/密级的应用/知识库访问控制。

**Architecture:** 使用独立的扩展表通过外键关联Dify原有表，所有新增代码放在 `api/extensions/enterprise/` 目录，通过Redis缓存提升权限判断性能。

**Tech Stack:**
- 后端: Python 3.10+, SQLAlchemy, Flask, Redis
- 前端: TypeScript, React, Next.js
- 数据库: PostgreSQL（Dify现有）

---

## 前置准备

### Task 0: 环境验证和目录创建

**目标:** 确保开发环境就绪，创建必要的目录结构

**Files:**
- Create: `api/extensions/enterprise/__init__.py`
- Create: `api/extensions/enterprise/models/__init__.py`
- Create: `api/extensions/enterprise/services/__init__.py`
- Create: `api/extensions/enterprise/controllers/__init__.py`
- Create: `api/extensions/enterprise/libs/__init__.py`
- Create: `api/extensions/enterprise/errors/__init__.py`
- Create: `api/extensions/enterprise/middleware/__init__.py`

**Step 1: 创建目录结构**

```bash
cd api
mkdir -p extensions/enterprise/{models,services,controllers,libs,errors,middleware,migrations/versions}
```

**Step 2: 创建 __init__.py 文件**

```bash
touch extensions/enterprise/__init__.py
touch extensions/enterprise/models/__init__.py
touch extensions/enterprise/services/__init__.py
touch extensions/enterprise/controllers/__init__.py
touch extensions/enterprise/libs/__init__.py
touch extensions/enterprise/errors/__init__.py
touch extensions/enterprise/middleware/__init__.py
```

**Step 3: 验证目录创建**

Run: `ls -la api/extensions/enterprise/`
Expected: 显示所有创建的目录和__init__.py文件

**Step 4: 提交**

```bash
git add api/extensions/enterprise/
git commit -m "feat: create enterprise extension directory structure"
```

---

## 阶段一：数据库层（Models）

### Task 1: 创建基础模型类和异常定义

**目标:** 创建模型基类和自定义异常

**Files:**
- Create: `api/extensions/enterprise/models/base.py`
- Create: `api/extensions/enterprise/errors/exceptions.py`

**Step 1: 创建模型基类**

```python
# api/extensions/enterprise/models/base.py
"""
Enterprise extension models base class.
"""
from datetime import datetime
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all enterprise models."""
    pass


class TypeBase(Base):
    """Base model with common fields."""
    __abstract__ = True

    id: Mapped[str] = mapped_column(
        sa.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime,
        server_default=sa.func.current_timestamp(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime,
        server_default=sa.func.current_timestamp(),
        nullable=False,
        onupdate=sa.func.current_timestamp()
    )
```

**Step 2: 创建异常类**

```python
# api/extensions/enterprise/errors/exceptions.py
"""
Enterprise extension exceptions.
"""
from typing import Any


class EnterpriseError(Exception):
    """Base exception for enterprise extension."""
    code = "enterprise_error"
    http_status = 500

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details
        }


class AccountNotFoundError(EnterpriseError):
    """Enterprise account not found."""
    code = "account_not_found"
    http_status = 404


class DuplicateUsernameError(EnterpriseError):
    """Username already exists."""
    code = "duplicate_username"
    http_status = 409


class PermissionDeniedError(EnterpriseError):
    """Permission denied."""
    code = "permission_denied"
    http_status = 403


class InvalidClassificationLevelError(EnterpriseError):
    """Invalid classification level."""
    code = "invalid_classification_level"
    http_status = 400


class DepartmentNotFoundError(EnterpriseError):
    """Department not found."""
    code = "department_not_found"
    http_status = 404


class InvalidDepartmentMoveError(EnterpriseError):
    """Invalid department move operation."""
    code = "invalid_department_move"
    http_status = 400
```

**Step 3: 运行Python导入验证**

Run: `cd api && uv run python -c "from extensions.enterprise.models.base import TypeBase; from extensions.enterprise.errors.exceptions import EnterpriseError; print('Import successful')"`
Expected: `Import successful`

**Step 4: 提交**

```bash
git add api/extensions/enterprise/models/base.py api/extensions/enterprise/errors/exceptions.py
git commit -m "feat: add enterprise extension base model and exceptions"
```

---

### Task 2: 创建密级配置模型

**目标:** 创建密级配置表模型

**Files:**
- Create: `api/extensions/enterprise/models/classification_level.py`
- Create: `api/tests/unit_tests/extensions/enterprise/test_classification_level.py`

**Step 1: 编写失败的测试**

```python
# api/tests/unit_tests/extensions/enterprise/test_classification_level.py
"""
Tests for ClassificationLevel model.
"""
import pytest
from extensions.enterprise.models.classification_level import ClassificationLevel


class TestClassificationLevel:
    """Test ClassificationLevel model."""

    def test_create_classification_level(self, db_session):
        """Test creating a classification level."""
        # Arrange
        level = ClassificationLevel(
            tenant_id="test-tenant-id",
            code=10,
            name="机密",
            level=4,
            sort_order=1
        )

        # Act
        db_session.add(level)
        db_session.commit()
        db_session.refresh(level)

        # Assert
        assert level.id is not None
        assert level.code == 10
        assert level.name == "机密"
        assert level.level == 4
        assert level.enabled is True

    def test_classification_level_str_representation(self, db_session):
        """Test string representation of classification level."""
        # Arrange
        level = ClassificationLevel(
            tenant_id="test-tenant-id",
            code=20,
            name="秘密",
            level=3,
            sort_order=2
        )
        db_session.add(level)
        db_session.commit()

        # Act & Assert
        assert str(level) == "秘密(20)"
```

**Step 2: 运行测试验证失败**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_classification_level.py -v`
Expected: `ImportError: cannot import name 'ClassificationLevel'`

**Step 3: 实现ClassificationLevel模型**

```python
# api/extensions/enterprise/models/classification_level.py
"""
Classification level model.
"""
import sqlalchemy as sa
from sqlalchemy import String, SmallInteger, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from .base import TypeBase


class ClassificationLevel(TypeBase):
    """
    Classification level (密级) configuration.

    密级编码规范（数值越小密级越高）:
    - 10: 机密 (Confidential) - level 4
    - 20: 秘密 (Secret) - level 3
    - 30: 内部 (Internal) - level 2
    - 40: 非密 (Unclassified) - level 1
    """
    __tablename__ = "enterprise_classification_levels"

    tenant_id: Mapped[str] = mapped_column(
        String(36),
        sa.ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    code: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        unique=True
    )
    name: Mapped[str] = mapped_column(
        String(32),
        nullable=False
    )
    level: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
        default=True
    )

    __table_args__ = (
        sa.Index("idx_enterprise_classification_levels_tenant", "tenant_id"),
    )

    def __str__(self) -> str:
        return f"{self.name}({self.code})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "code": self.code,
            "name": self.name,
            "level": self.level,
            "sort_order": self.sort_order,
            "enabled": self.enabled,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
```

**Step 4: 运行测试验证通过**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_classification_level.py -v`
Expected: `PASSED`

**Step 5: 提交**

```bash
git add api/extensions/enterprise/models/classification_level.py api/tests/unit_tests/extensions/enterprise/test_classification_level.py
git commit -m "feat: add ClassificationLevel model with tests"
```

---

### Task 3: 创建部门模型

**目标:** 创建支持树形结构的部门模型

**Files:**
- Create: `api/extensions/enterprise/models/enterprise_department.py`
- Create: `api/tests/unit_tests/extensions/enterprise/test_enterprise_department.py`

**Step 1: 编写失败的测试**

```python
# api/tests/unit_tests/extensions/enterprise/test_enterprise_department.py
"""
Tests for EnterpriseDepartment model.
"""
import pytest
from extensions.enterprise.models.enterprise_department import EnterpriseDepartment


class TestEnterpriseDepartment:
    """Test EnterpriseDepartment model."""

    def test_create_root_department(self, db_session):
        """Test creating a root department."""
        # Arrange & Act
        dept = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="总公司",
            parent_id=None,
            path="/",
            level=0,
            sort_order=0
        )
        db_session.add(dept)
        db_session.commit()
        db_session.refresh(dept)

        # Assert
        assert dept.id is not None
        assert dept.name == "总公司"
        assert dept.parent_id is None
        assert dept.path == "/"
        assert dept.level == 0

    def test_create_child_department(self, db_session):
        """Test creating a child department."""
        # Arrange
        parent = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="总公司",
            parent_id=None,
            path="/",
            level=0,
            sort_order=0
        )
        db_session.add(parent)
        db_session.flush()

        # Act
        child = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="研发部",
            parent_id=parent.id,
            path=f"/{parent.id}/",
            level=1,
            sort_order=0
        )
        db_session.add(child)
        db_session.commit()
        db_session.refresh(child)

        # Assert
        assert child.parent_id == parent.id
        assert child.path == f"/{parent.id}/"
        assert child.level == 1

    def test_get_subtree_departments(self, db_session):
        """Test getting all departments in subtree."""
        # Arrange
        root = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="总公司",
            parent_id=None,
            path="/",
            level=0,
            sort_order=0
        )
        db_session.add(root)
        db_session.flush()

        child1 = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="研发部",
            parent_id=root.id,
            path=f"/{root.id}/",
            level=1,
            sort_order=0
        )
        db_session.add(child1)
        db_session.flush()

        child2 = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="市场部",
            parent_id=root.id,
            path=f"/{root.id}/",
            level=1,
            sort_order=1
        )
        db_session.add(child2)
        db_session.flush()

        grandchild = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="前端组",
            parent_id=child1.id,
            path=f"/{root.id}/{child1.id}/",
            level=2,
            sort_order=0
        )
        db_session.add(grandchild)
        db_session.commit()

        # Act
        from sqlalchemy import or_
        subtree = db_session.query(EnterpriseDepartment).filter(
            or_(
                EnterpriseDepartment.id == root.id,
                EnterpriseDepartment.path.like(f"{root.path}%")
            )
        ).order_by(EnterpriseDepartment.level).all()

        # Assert
        assert len(subtree) == 4
        assert subtree[0].name == "总公司"
        assert subtree[1].name in ["研发部", "市场部"]
        assert subtree[3].name == "前端组"
```

**Step 2: 运行测试验证失败**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_enterprise_department.py -v`
Expected: `ImportError: cannot import name 'EnterpriseDepartment'`

**Step 3: 实现EnterpriseDepartment模型**

```python
# api/extensions/enterprise/models/enterprise_department.py
"""
Enterprise department model with tree structure.
"""
import sqlalchemy as sa
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

from .base import TypeBase


class EnterpriseDepartment(TypeBase):
    """
    Enterprise department with tree structure.

    Uses materialized path pattern for efficient subtree queries.
    """
    __tablename__ = "enterprise_departments"

    tenant_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    parent_id: Mapped[str | None] = mapped_column(
        sa.String(36),
        sa.ForeignKey("enterprise_departments.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    name: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )
    path: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
        index=True
    )
    level: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
        default=0
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
        default=0
    )
    external_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        index=True
    )

    __table_args__ = (
        sa.Index("idx_enterprise_departments_tenant", "tenant_id"),
        sa.Index("idx_enterprise_departments_parent", "parent_id"),
        sa.Index("idx_enterprise_departments_path", "path"),
        sa.Index("idx_enterprise_departments_external_id", "external_id"),
    )

    def __str__(self) -> str:
        indent = "  " * self.level
        return f"{indent}{self.name}"

    def to_dict(self, include_children: bool = False) -> dict:
        """Convert to dictionary."""
        data = {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "parent_id": self.parent_id,
            "name": self.name,
            "path": self.path,
            "level": self.level,
            "sort_order": self.sort_order,
            "external_id": self.external_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
        if include_children:
            data["children"] = []
        return data

    @property
    def is_root(self) -> bool:
        """Check if this is a root department."""
        return self.parent_id is None
```

**Step 4: 运行测试验证通过**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_enterprise_department.py -v`
Expected: `PASSED`

**Step 5: 提交**

```bash
git add api/extensions/enterprise/models/enterprise_department.py api/tests/unit_tests/extensions/enterprise/test_enterprise_department.py
git commit -m "feat: add EnterpriseDepartment model with tree structure"
```

---

### Task 4: 创建企业用户模型

**目标:** 创建企业用户扩展模型

**Files:**
- Create: `api/extensions/enterprise/models/enterprise_account.py`
- Create: `api/tests/unit_tests/extensions/enterprise/test_enterprise_account.py`

**Step 1: 编写失败的测试**

```python
# api/tests/unit_tests/extensions/enterprise/test_enterprise_account.py
"""
Tests for EnterpriseAccount model.
"""
import pytest
from extensions.enterprise.models.enterprise_account import EnterpriseAccount
from extensions.enterprise.errors.exceptions import DuplicateUsernameError


class TestEnterpriseAccount:
    """Test EnterpriseAccount model."""

    def test_create_enterprise_account(self, db_session):
        """Test creating an enterprise account."""
        # Arrange & Act
        account = EnterpriseAccount(
            account_id="test-account-id",
            username="zhangsan",
            department_id="dept-001",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account)
        db_session.commit()
        db_session.refresh(account)

        # Assert
        assert account.id is not None
        assert account.account_id == "test-account-id"
        assert account.username == "zhangsan"
        assert account.classification_level == 30
        assert account.status == "enabled"

    def test_duplicate_username_raises_error(self, db_session):
        """Test that duplicate username raises error."""
        # Arrange
        account1 = EnterpriseAccount(
            account_id="account-1",
            username="duplicate",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account1)
        db_session.commit()

        # Act & Assert
        account2 = EnterpriseAccount(
            account_id="account-2",
            username="duplicate",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account2)

        with pytest.raises(Exception):  # IntegrityError from unique constraint
            db_session.commit()

    def test_username_must_be_unique(self, db_session):
        """Test username uniqueness constraint."""
        # Arrange
        account1 = EnterpriseAccount(
            account_id="account-1",
            username="uniqueuser",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account1)
        db_session.commit()

        # Act
        account2 = EnterpriseAccount(
            account_id="account-2",
            username="uniqueuser",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account2)

        # Assert
        with pytest.raises(Exception):
            db_session.commit()

    def test_account_id_must_be_unique(self, db_session):
        """Test account_id uniqueness constraint."""
        # Arrange
        account1 = EnterpriseAccount(
            account_id="same-account-id",
            username="user1",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account1)
        db_session.commit()

        # Act
        account2 = EnterpriseAccount(
            account_id="same-account-id",
            username="user2",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account2)

        # Assert
        with pytest.raises(Exception):
            db_session.commit()
```

**Step 2: 运行测试验证失败**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_enterprise_account.py -v`
Expected: `ImportError: cannot import name 'EnterpriseAccount'`

**Step 3: 实现EnterpriseAccount模型**

```python
# api/extensions/enterprise/models/enterprise_account.py
"""
Enterprise account extension model.
"""
import sqlalchemy as sa
from sqlalchemy import String, SmallInteger, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from .base import TypeBase


class EnterpriseAccount(TypeBase):
    """
    Enterprise account extension.

    Extends Dify's Account with:
    - username: Globally unique username
    - department_id: Department membership
    - classification_level: Security classification level
    - status: Account status (enabled/disabled)
    - external_id: External system user ID for sync
    """
    __tablename__ = "enterprise_accounts"

    account_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    username: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True
    )
    department_id: Mapped[str | None] = mapped_column(
        sa.String(36),
        sa.ForeignKey("enterprise_departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    classification_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default="'enabled'",
        default="enabled"
    )
    external_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        index=True
    )
    synced_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    __table_args__ = (
        sa.Index("idx_enterprise_accounts_username", "username"),
        sa.Index("idx_enterprise_accounts_department", "department_id"),
        sa.Index("idx_enterprise_accounts_classification", "classification_level"),
        sa.Index("idx_enterprise_accounts_external_id", "external_id"),
        sa.CheckConstraint(
            "status IN ('enabled', 'disabled')",
            name="check_enterprise_accounts_status"
        ),
    )

    def __str__(self) -> str:
        return f"{self.username} ({self.status})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "account_id": self.account_id,
            "username": self.username,
            "department_id": self.department_id,
            "classification_level": self.classification_level,
            "status": self.status,
            "external_id": self.external_id,
            "synced_at": self.synced_at.isoformat() if self.synced_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    @property
    def is_enabled(self) -> bool:
        """Check if account is enabled."""
        return self.status == "enabled"

    @classmethod
    def get_by_account_id(cls, account_id: str) -> "EnterpriseAccount | None":
        """Get enterprise account by Dify account ID."""
        from extensions.ext_database import db
        return db.session.query(cls).filter(cls.account_id == account_id).first()

    @classmethod
    def get_by_username(cls, username: str) -> "EnterpriseAccount | None":
        """Get enterprise account by username."""
        from extensions.ext_database import db
        return db.session.query(cls).filter(cls.username == username).first()
```

**Step 4: 运行测试验证通过**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_enterprise_account.py -v`
Expected: `PASSED`

**Step 5: 提交**

```bash
git add api/extensions/enterprise/models/enterprise_account.py api/tests/unit_tests/extensions/enterprise/test_enterprise_account.py
git commit -m "feat: add EnterpriseAccount model with uniqueness constraints"
```

---

### Task 5: 创建应用扩展和授权模型

**目标:** 创建应用扩展和应用授权模型

**Files:**
- Create: `api/extensions/enterprise/models/enterprise_app.py`
- Create: `api/tests/unit_tests/extensions/enterprise/test_enterprise_app.py`

**Step 1: 编写失败的测试**

```python
# api/tests/unit_tests/extensions/enterprise/test_enterprise_app.py
"""
Tests for EnterpriseApp and EnterpriseAppPermission models.
"""
import pytest
from extensions.enterprise.models.enterprise_app import EnterpriseApp, EnterpriseAppPermission


class TestEnterpriseApp:
    """Test EnterpriseApp model."""

    def test_create_enterprise_app(self, db_session):
        """Test creating an enterprise app."""
        # Arrange & Act
        app = EnterpriseApp(
            app_id="test-app-id",
            scope="department",
            classification_level=30
        )
        db_session.add(app)
        db_session.commit()
        db_session.refresh(app)

        # Assert
        assert app.id is not None
        assert app.app_id == "test-app-id"
        assert app.scope == "department"
        assert app.classification_level == 30

    def test_app_scope_validation(self, db_session):
        """Test valid app scopes."""
        # Arrange
        valid_scopes = ["department", "company", "public", "specified"]

        # Act & Assert
        for scope in valid_scopes:
            app = EnterpriseApp(
                app_id=f"app-{scope}",
                scope=scope,
                classification_level=30
            )
            db_session.add(app)
            db_session.commit()

    def test_app_id_must_be_unique(self, db_session):
        """Test app_id uniqueness constraint."""
        # Arrange
        app1 = EnterpriseApp(
            app_id="same-app-id",
            scope="department",
            classification_level=30
        )
        db_session.add(app1)
        db_session.commit()

        # Act
        app2 = EnterpriseApp(
            app_id="same-app-id",
            scope="company",
            classification_level=20
        )
        db_session.add(app2)

        # Assert
        with pytest.raises(Exception):
            db_session.commit()


class TestEnterpriseAppPermission:
    """Test EnterpriseAppPermission model."""

    def test_grant_permission_to_account(self, db_session):
        """Test granting permission to an account."""
        # Arrange
        app = EnterpriseApp(
            app_id="test-app-id",
            scope="specified",
            classification_level=10
        )
        db_session.add(app)
        db_session.flush()

        # Act
        permission = EnterpriseAppPermission(
            enterprise_app_id=app.id,
            account_id="account-123",
            granted_by="admin-456"
        )
        db_session.add(permission)
        db_session.commit()
        db_session.refresh(permission)

        # Assert
        assert permission.id is not None
        assert permission.enterprise_app_id == app.id
        assert permission.account_id == "account-123"
        assert permission.department_id is None

    def test_grant_permission_to_department(self, db_session):
        """Test granting permission to a department."""
        # Arrange
        app = EnterpriseApp(
            app_id="test-app-id",
            scope="specified",
            classification_level=10
        )
        db_session.add(app)
        db_session.flush()

        # Act
        permission = EnterpriseAppPermission(
            enterprise_app_id=app.id,
            department_id="dept-123",
            granted_by="admin-456"
        )
        db_session.add(permission)
        db_session.commit()
        db_session.refresh(permission)

        # Assert
        assert permission.department_id == "dept-123"
        assert permission.account_id is None

    def test_unique_permission_constraint(self, db_session):
        """Test that same permission cannot be granted twice."""
        # Arrange
        app = EnterpriseApp(
            app_id="test-app-id",
            scope="specified",
            classification_level=10
        )
        db_session.add(app)
        db_session.flush()

        permission1 = EnterpriseAppPermission(
            enterprise_app_id=app.id,
            account_id="account-123",
            granted_by="admin-456"
        )
        db_session.add(permission1)
        db_session.commit()

        # Act
        permission2 = EnterpriseAppPermission(
            enterprise_app_id=app.id,
            account_id="account-123",
            granted_by="admin-456"
        )
        db_session.add(permission2)

        # Assert
        with pytest.raises(Exception):
            db_session.commit()
```

**Step 2: 运行测试验证失败**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_enterprise_app.py -v`
Expected: `ImportError: cannot import name 'EnterpriseApp'`

**Step 3: 实现EnterpriseApp和EnterpriseAppPermission模型**

```python
# api/extensions/enterprise/models/enterprise_app.py
"""
Enterprise app extension and permission models.
"""
import sqlalchemy as sa
from sqlalchemy import String, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from .base import TypeBase


class EnterpriseApp(TypeBase):
    """
    Enterprise app extension.

    Extends Dify's App with:
    - scope: Access scope (department/company/public/specified)
    - classification_level: Security classification level
    """
    __tablename__ = "enterprise_apps"

    app_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("apps.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    scope: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default="'department'",
        default="department"
    )
    classification_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )

    __table_args__ = (
        sa.Index("idx_enterprise_apps_classification", "classification_level"),
        sa.Index("idx_enterprise_apps_scope", "scope"),
        sa.CheckConstraint(
            "scope IN ('department', 'company', 'public', 'specified')",
            name="check_enterprise_apps_scope"
        ),
    )

    def __str__(self) -> str:
        return f"App({self.app_id}, scope={self.scope}, level={self.classification_level})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "app_id": self.app_id,
            "scope": self.scope,
            "classification_level": self.classification_level,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def get_by_app_id(cls, app_id: str) -> "EnterpriseApp | None":
        """Get enterprise app by Dify app ID."""
        from extensions.ext_database import db
        return db.session.query(cls).filter(cls.app_id == app_id).first()


class EnterpriseAppPermission(TypeBase):
    """
    Enterprise app permission grant.

    Grants explicit access to an app for:
    - A specific account
    - All members of a department
    """
    __tablename__ = "enterprise_app_permissions"

    enterprise_app_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("enterprise_apps.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    account_id: Mapped[str | None] = mapped_column(
        sa.String(36),
        sa.ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    department_id: Mapped[str | None] = mapped_column(
        sa.String(36),
        sa.ForeignKey("enterprise_departments.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    granted_by: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False
    )

    __table_args__ = (
        sa.Index("idx_enterprise_app_permissions_app", "enterprise_app_id"),
        sa.Index("idx_enterprise_app_permissions_account", "account_id"),
        sa.Index("idx_enterprise_app_permissions_department", "department_id"),
        sa.UniqueConstraint(
            "enterprise_app_id",
            "account_id",
            "department_id",
            name="unique_enterprise_app_permission"
        ),
        sa.CheckConstraint(
            "(account_id IS NOT NULL AND department_id IS NULL) OR "
            "(account_id IS NULL AND department_id IS NOT NULL)",
            name="check_enterprise_app_permission_target"
        ),
    )

    def __str__(self) -> str:
        target = self.account_id or self.department_id
        return f"Permission({self.enterprise_app_id} -> {target})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "enterprise_app_id": self.enterprise_app_id,
            "account_id": self.account_id,
            "department_id": self.department_id,
            "granted_by": self.granted_by,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

    @property
    def target_type(self) -> str | None:
        """Get the type of permission target."""
        return "account" if self.account_id else "department" if self.department_id else None
```

**Step 4: 运行测试验证通过**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_enterprise_app.py -v`
Expected: `PASSED`

**Step 5: 提交**

```bash
git add api/extensions/enterprise/models/enterprise_app.py api/tests/unit_tests/extensions/enterprise/test_enterprise_app.py
git commit -m "feat: add EnterpriseApp and EnterpriseAppPermission models"
```

---

### Task 6: 创建知识库和文档扩展模型

**目标:** 创建知识库和文档扩展模型

**Files:**
- Create: `api/extensions/enterprise/models/enterprise_dataset.py`
- Create: `api/tests/unit_tests/extensions/enterprise/test_enterprise_dataset.py`

**Step 1: 编写失败的测试**

```python
# api/tests/unit_tests/extensions/enterprise/test_enterprise_dataset.py
"""
Tests for EnterpriseDataset and EnterpriseDocument models.
"""
import pytest
from extensions.enterprise.models.enterprise_dataset import EnterpriseDataset, EnterpriseDocument


class TestEnterpriseDataset:
    """Test EnterpriseDataset model."""

    def test_create_enterprise_dataset(self, db_session):
        """Test creating an enterprise dataset."""
        # Arrange & Act
        dataset = EnterpriseDataset(
            dataset_id="test-dataset-id",
            classification_level=30,
            calculated_level=30
        )
        db_session.add(dataset)
        db_session.commit()
        db_session.refresh(dataset)

        # Assert
        assert dataset.id is not None
        assert dataset.dataset_id == "test-dataset-id"
        assert dataset.classification_level == 30
        assert dataset.calculated_level == 30

    def test_dataset_id_must_be_unique(self, db_session):
        """Test dataset_id uniqueness constraint."""
        # Arrange
        dataset1 = EnterpriseDataset(
            dataset_id="same-dataset-id",
            classification_level=30,
            calculated_level=30
        )
        db_session.add(dataset1)
        db_session.commit()

        # Act
        dataset2 = EnterpriseDataset(
            dataset_id="same-dataset-id",
            classification_level=20,
            calculated_level=20
        )
        db_session.add(dataset2)

        # Assert
        with pytest.raises(Exception):
            db_session.commit()


class TestEnterpriseDocument:
    """Test EnterpriseDocument model."""

    def test_create_enterprise_document(self, db_session):
        """Test creating an enterprise document."""
        # Arrange & Act
        doc = EnterpriseDocument(
            document_id="test-doc-id",
            classification_level=20
        )
        db_session.add(doc)
        db_session.commit()
        db_session.refresh(doc)

        # Assert
        assert doc.id is not None
        assert doc.document_id == "test-doc-id"
        assert doc.classification_level == 20

    def test_document_id_must_be_unique(self, db_session):
        """Test document_id uniqueness constraint."""
        # Arrange
        doc1 = EnterpriseDocument(
            document_id="same-doc-id",
            classification_level=30
        )
        db_session.add(doc1)
        db_session.commit()

        # Act
        doc2 = EnterpriseDocument(
            document_id="same-doc-id",
            classification_level=20
        )
        db_session.add(doc2)

        # Assert
        with pytest.raises(Exception):
            db_session.commit()
```

**Step 2: 运行测试验证失败**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_enterprise_dataset.py -v`
Expected: `ImportError: cannot import name 'EnterpriseDataset'`

**Step 3: 实现EnterpriseDataset和EnterpriseDocument模型**

```python
# api/extensions/enterprise/models/enterprise_dataset.py
"""
Enterprise dataset and document extension models.
"""
import sqlalchemy as sa
from sqlalchemy import String, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from .base import TypeBase


class EnterpriseDataset(TypeBase):
    """
    Enterprise dataset extension.

    Extends Dify's Dataset with:
    - classification_level: Base security classification level
    - calculated_level: Actual level (highest of contained documents)
    """
    __tablename__ = "enterprise_datasets"

    dataset_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    classification_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )
    calculated_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )

    __table_args__ = (
        sa.Index("idx_enterprise_datasets_classification", "classification_level"),
    )

    def __str__(self) -> str:
        return f"Dataset({self.dataset_id}, level={self.calculated_level})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "classification_level": self.classification_level,
            "calculated_level": self.calculated_level,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def get_by_dataset_id(cls, dataset_id: str) -> "EnterpriseDataset | None":
        """Get enterprise dataset by Dify dataset ID."""
        from extensions.ext_database import db
        return db.session.query(cls).filter(cls.dataset_id == dataset_id).first()

    def recalculate_level(self) -> int:
        """
        Recalculate the actual classification level based on contained documents.

        Returns the new calculated level (minimum of document levels).
        """
        from extensions.ext_database import db
        from extensions.enterprise.models.enterprise_dataset import EnterpriseDocument

        # Get all documents in this dataset
        from models.model import Document
        documents = db.session.query(
            EnterpriseDocument.classification_level
        ).join(
            Document, Document.id == EnterpriseDocument.document_id
        ).filter(
            Document.dataset_id == self.dataset_id,
            Document.enabled == True,
            Document.archived == False
        ).all()

        if documents:
            # Get the minimum level (highest classification)
            self.calculated_level = min(doc.classification_level for doc in documents)
        else:
            self.calculated_level = self.classification_level

        db.session.commit()
        return self.calculated_level


class EnterpriseDocument(TypeBase):
    """
    Enterprise document extension.

    Extends Dify's Document with classification level.
    """
    __tablename__ = "enterprise_documents"

    document_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    classification_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )

    __table_args__ = (
        sa.Index("idx_enterprise_documents_classification", "classification_level"),
    )

    def __str__(self) -> str:
        return f"Document({self.document_id}, level={self.classification_level})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "document_id": self.document_id,
            "classification_level": self.classification_level,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def get_by_document_id(cls, document_id: str) -> "EnterpriseDocument | None":
        """Get enterprise document by Dify document ID."""
        from extensions.ext_database import db
        return db.session.query(cls).filter(cls.document_id == document_id).first()
```

**Step 4: 运行测试验证通过**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/test_enterprise_dataset.py -v`
Expected: `PASSED`

**Step 5: 提交**

```bash
git add api/extensions/enterprise/models/enterprise_dataset.py api/tests/unit_tests/extensions/enterprise/test_enterprise_dataset.py
git commit -m "feat: add EnterpriseDataset and EnterpriseDocument models"
```

---

### Task 7: 创建模型__init__.py导出

**目标:** 创建模型模块导出文件

**Files:**
- Modify: `api/extensions/enterprise/models/__init__.py`

**Step 1: 创建模型导出文件**

```python
# api/extensions/enterprise/models/__init__.py
"""
Enterprise extension models.

This module exports all enterprise-related models for easy importing.
"""
from .base import Base, TypeBase
from .classification_level import ClassificationLevel
from .enterprise_department import EnterpriseDepartment
from .enterprise_account import EnterpriseAccount
from .enterprise_app import EnterpriseApp, EnterpriseAppPermission
from .enterprise_dataset import EnterpriseDataset, EnterpriseDocument

__all__ = [
    "Base",
    "TypeBase",
    "ClassificationLevel",
    "EnterpriseDepartment",
    "EnterpriseAccount",
    "EnterpriseApp",
    "EnterpriseAppPermission",
    "EnterpriseDataset",
    "EnterpriseDocument",
]
```

**Step 2: 验证导入**

Run: `cd api && uv run python -c "from extensions.enterprise.models import EnterpriseAccount, EnterpriseDepartment, EnterpriseApp; print('All models imported successfully')"`
Expected: `All models imported successfully`

**Step 3: 提交**

```bash
git add api/extensions/enterprise/models/__init__.py
git commit -m "feat: export all enterprise models from __init__.py"
```

---

### Task 8: 创建数据库迁移脚本

**目标:** 创建Alembic迁移脚本来创建所有扩展表

**Files:**
- Create: `api/extensions/enterprise/migrations/versions/2026_03_11_init_enterprise_extensions.py`

**Step 1: 创建迁移脚本**

```python
# api/extensions/enterprise/migrations/versions/2026_03_11_init_enterprise_extensions.py
"""
init enterprise extensions

Revision ID: 2026_03_11_init
Revises:
Create Date: 2026-03-11
"""
import uuid
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '2026_03_11_init'
down_revision = None
branch_labels = ('enterprise',)
depends_on = None


def upgrade() -> None:
    """Create enterprise extension tables."""

    # Create enterprise_classification_levels table
    op.create_table(
        'enterprise_classification_levels',
        sa.Column('id', sa.String(36), primary_key=True, default=lambda: str(uuid.uuid4())),
        sa.Column('tenant_id', sa.String(36), sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('code', sa.SmallInteger, nullable=False, unique=True),
        sa.Column('name', sa.String(32), nullable=False),
        sa.Column('level', sa.Integer, nullable=False),
        sa.Column('sort_order', sa.Integer, nullable=False),
        sa.Column('enabled', sa.Boolean, nullable=False, server_default='true', default=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.PrimaryKeyConstraint('id', name='enterprise_classification_level_pkey'),
        sa.Index('idx_enterprise_classification_levels_tenant', 'tenant_id'),
    )

    # Create enterprise_departments table
    op.create_table(
        'enterprise_departments',
        sa.Column('id', sa.String(36), primary_key=True, default=lambda: str(uuid.uuid4())),
        sa.Column('tenant_id', sa.String(36), sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('parent_id', sa.String(36), sa.ForeignKey('enterprise_departments.id', ondelete='CASCADE'), nullable=True),
        sa.Column('name', sa.String(128), nullable=False),
        sa.Column('path', sa.String(1024), nullable=False),
        sa.Column('level', sa.Integer, nullable=False, server_default='0', default=0),
        sa.Column('sort_order', sa.Integer, nullable=False, server_default='0', default=0),
        sa.Column('external_id', sa.String(128), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.PrimaryKeyConstraint('id', name='enterprise_department_pkey'),
        sa.Index('idx_enterprise_departments_tenant', 'tenant_id'),
        sa.Index('idx_enterprise_departments_parent', 'parent_id'),
        sa.Index('idx_enterprise_departments_path', 'path'),
        sa.Index('idx_enterprise_departments_external_id', 'external_id'),
    )

    # Create enterprise_accounts table
    op.create_table(
        'enterprise_accounts',
        sa.Column('id', sa.String(36), primary_key=True, default=lambda: str(uuid.uuid4())),
        sa.Column('account_id', sa.String(36), sa.ForeignKey('accounts.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('username', sa.String(64), nullable=False, unique=True),
        sa.Column('department_id', sa.String(36), sa.ForeignKey('enterprise_departments.id', ondelete='SET NULL'), nullable=True),
        sa.Column('classification_level', sa.SmallInteger, nullable=False, server_default='30', default=30),
        sa.Column('status', sa.String(16), nullable=False, server_default="'enabled'", default='enabled'),
        sa.Column('external_id', sa.String(128), nullable=True),
        sa.Column('synced_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.PrimaryKeyConstraint('id', name='enterprise_account_pkey'),
        sa.Index('idx_enterprise_accounts_username', 'username'),
        sa.Index('idx_enterprise_accounts_department', 'department_id'),
        sa.Index('idx_enterprise_accounts_classification', 'classification_level'),
        sa.Index('idx_enterprise_accounts_external_id', 'external_id'),
        sa.CheckConstraint("status IN ('enabled', 'disabled')", name='check_enterprise_accounts_status'),
    )

    # Create enterprise_apps table
    op.create_table(
        'enterprise_apps',
        sa.Column('id', sa.String(36), primary_key=True, default=lambda: str(uuid.uuid4())),
        sa.Column('app_id', sa.String(36), sa.ForeignKey('apps.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('scope', sa.String(32), nullable=False, server_default="'department'", default='department'),
        sa.Column('classification_level', sa.SmallInteger, nullable=False, server_default='30', default=30),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.PrimaryKeyConstraint('id', name='enterprise_app_pkey'),
        sa.Index('idx_enterprise_apps_classification', 'classification_level'),
        sa.Index('idx_enterprise_apps_scope', 'scope'),
        sa.CheckConstraint("scope IN ('department', 'company', 'public', 'specified')", name='check_enterprise_apps_scope'),
    )

    # Create enterprise_app_permissions table
    op.create_table(
        'enterprise_app_permissions',
        sa.Column('id', sa.String(36), primary_key=True, default=lambda: str(uuid.uuid4())),
        sa.Column('enterprise_app_id', sa.String(36), sa.ForeignKey('enterprise_apps.id', ondelete='CASCADE'), nullable=False),
        sa.Column('account_id', sa.String(36), sa.ForeignKey('accounts.id', ondelete='CASCADE'), nullable=True),
        sa.Column('department_id', sa.String(36), sa.ForeignKey('enterprise_departments.id', ondelete='CASCADE'), nullable=True),
        sa.Column('granted_by', sa.String(36), sa.ForeignKey('accounts.id', ondelete='CASCADE'), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.PrimaryKeyConstraint('id', name='enterprise_app_permission_pkey'),
        sa.Index('idx_enterprise_app_permissions_app', 'enterprise_app_id'),
        sa.Index('idx_enterprise_app_permissions_account', 'account_id'),
        sa.Index('idx_enterprise_app_permissions_department', 'department_id'),
        sa.UniqueConstraint('enterprise_app_id', 'account_id', 'department_id', name='unique_enterprise_app_permission'),
        sa.CheckConstraint(
            "(account_id IS NOT NULL AND department_id IS NULL) OR "
            "(account_id IS NULL AND department_id IS NOT NULL)",
            name='check_enterprise_app_permission_target'
        ),
    )

    # Create enterprise_datasets table
    op.create_table(
        'enterprise_datasets',
        sa.Column('id', sa.String(36), primary_key=True, default=lambda: str(uuid.uuid4())),
        sa.Column('dataset_id', sa.String(36), sa.ForeignKey('datasets.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('classification_level', sa.SmallInteger, nullable=False, server_default='30', default=30),
        sa.Column('calculated_level', sa.SmallInteger, nullable=False, server_default='30', default=30),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.PrimaryKeyConstraint('id', name='enterprise_dataset_pkey'),
        sa.Index('idx_enterprise_datasets_classification', 'classification_level'),
    )

    # Create enterprise_documents table
    op.create_table(
        'enterprise_documents',
        sa.Column('id', sa.String(36), primary_key=True, default=lambda: str(uuid.uuid4())),
        sa.Column('document_id', sa.String(36), sa.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('classification_level', sa.SmallInteger, nullable=False, server_default='30', default=30),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.PrimaryKeyConstraint('id', name='enterprise_document_pkey'),
        sa.Index('idx_enterprise_documents_classification', 'classification_level'),
    )

    # Insert default classification levels
    # Note: We use a fixed system tenant ID for global defaults
    system_tenant_id = '00000000-0000-0000-0000-000000000001'

    op.execute(
        sa.insert(sa.table(
            'enterprise_classification_levels',
            sa.column('id', sa.String(36)),
            sa.column('tenant_id', sa.String(36)),
            sa.column('code', sa.SmallInteger),
            sa.column('name', sa.String(32)),
            sa.column('level', sa.Integer),
            sa.column('sort_order', sa.Integer),
            sa.column('enabled', sa.Boolean),
            sa.column('created_at', sa.DateTime),
        )).values([
            {
                'id': '00000000-0000-0000-0000-000000000001',
                'tenant_id': system_tenant_id,
                'code': 10,
                'name': '机密',
                'level': 4,
                'sort_order': 1,
                'enabled': True,
                'created_at': sa.func.current_timestamp(),
            },
            {
                'id': '00000000-0000-0000-0000-000000000002',
                'tenant_id': system_tenant_id,
                'code': 20,
                'name': '秘密',
                'level': 3,
                'sort_order': 2,
                'enabled': True,
                'created_at': sa.func.current_timestamp(),
            },
            {
                'id': '00000000-0000-0000-0000-000000000003',
                'tenant_id': system_tenant_id,
                'code': 30,
                'name': '内部',
                'level': 2,
                'sort_order': 3,
                'enabled': True,
                'created_at': sa.func.current_timestamp(),
            },
            {
                'id': '00000000-0000-0000-0000-000000000004',
                'tenant_id': system_tenant_id,
                'code': 40,
                'name': '非密',
                'level': 1,
                'sort_order': 4,
                'enabled': True,
                'created_at': sa.func.current_timestamp(),
            },
        ])
    )


def downgrade() -> None:
    """Drop enterprise extension tables."""

    # Drop in reverse order of creation (due to foreign keys)
    op.drop_table('enterprise_documents')
    op.drop_table('enterprise_datasets')
    op.drop_table('enterprise_app_permissions')
    op.drop_table('enterprise_apps')
    op.drop_table('enterprise_accounts')
    op.drop_table('enterprise_departments')
    op.drop_table('enterprise_classification_levels')
```

**Step 2: 验证迁移脚本语法**

Run: `cd api && uv run python -c "from extensions.enterprise.migrations.versions.2026_03_11_init_enterprise_extensions import upgrade, downgrade; print('Migration script syntax OK')"`
Expected: `Migration script syntax OK`

**Step 3: 提交**

```bash
git add api/extensions/enterprise/migrations/
git commit -m "feat: add database migration script for enterprise extensions"
```

---

## 阶段二：服务层（Services）

### Task 9: 创建权限服务核心逻辑

**目标:** 实现权限判断的核心服务

**Files:**
- Create: `api/extensions/enterprise/services/permission_service.py`
- Create: `api/tests/unit_tests/extensions/enterprise/services/test_permission_service.py`

**Step 1: 编写失败的测试**

```python
# api/tests/unit_tests/extensions/enterprise/services/test_permission_service.py
"""
Tests for PermissionService.
"""
import pytest
from extensions.enterprise.services.permission_service import PermissionService
from extensions.enterprise.models import (
    EnterpriseAccount, EnterpriseDepartment,
    EnterpriseApp, EnterpriseAppPermission
)
from models.account import Account, TenantAccountRole


class TestPermissionService:
    """Test PermissionService."""

    def test_admin_can_access_any_app(self, db_session):
        """Admin can access any app regardless of restrictions."""
        # Arrange
        admin_account = Account(
            email="admin@test.com",
            name="Admin"
        )
        db_session.add(admin_account)
        db_session.flush()

        # Set role as admin
        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=admin_account.id,
            role="admin"
        )
        db_session.add(join)
        db_session.flush()

        # Create app with highest classification (10)
        app = EnterpriseApp(
            app_id="app-1",
            scope="specified",
            classification_level=10
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            admin_account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is True

    def test_normal_user_with_matching_classification_can_access(self, db_session):
        """User with sufficient classification level can access app."""
        # Arrange
        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session.add(account)
        db_session.flush()

        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session.add(join)
        db_session.flush()

        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=20,  # 秘密
            status="enabled"
        )
        db_session.add(enterprise_account)
        db_session.flush()

        app = EnterpriseApp(
            app_id="app-1",
            scope="company",
            classification_level=30  # 内部（更低）
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is True

    def test_normal_user_insufficient_classification_denied(self, db_session):
        """User with insufficient classification level is denied."""
        # Arrange
        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session.add(account)
        db_session.flush()

        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session.add(join)
        db_session.flush()

        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=40,  # 非密
            status="enabled"
        )
        db_session.add(enterprise_account)
        db_session.flush()

        app = EnterpriseApp(
            app_id="app-1",
            scope="company",
            classification_level=10  # 机密（更高）
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is False

    def test_disabled_user_denied(self, db_session):
        """Disabled user cannot access any app."""
        # Arrange
        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session.add(account)
        db_session.flush()

        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session.add(join)
        db_session.flush()

        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=10,
            status="disabled"  # Disabled
        )
        db_session.add(enterprise_account)
        db_session.flush()

        app = EnterpriseApp(
            app_id="app-1",
            scope="public",
            classification_level=40
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is False

    def test_public_scope_accessible_to_all(self, db_session):
        """Public apps are accessible to all enabled users."""
        # Arrange
        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session.add(account)
        db_session.flush()

        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session.add(join)
        db_session.flush()

        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=40,
            status="enabled"
        )
        db_session.add(enterprise_account)
        db_session.flush()

        app = EnterpriseApp(
            app_id="app-1",
            scope="public",
            classification_level=10  # Even highest classification
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is True
```

**Step 2: 运行测试验证失败**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/services/test_permission_service.py -v`
Expected: `ImportError: cannot import name 'PermissionService'`

**Step 3: 实现PermissionService**

```python
# api/extensions/enterprise/services/permission_service.py
"""
Permission service for enterprise access control.

Implements access control logic based on:
- User role (admin/owner bypass restrictions)
- User classification level
- App/Dataset classification level
- App scope (department/company/public/specified)
- Explicit permission grants
- User account status
"""
import logging
import sqlalchemy as sa
from typing import Literal

from extensions.ext_database import db
from extensions.ext_redis import redis_client
from extensions.enterprise.models import (
    EnterpriseAccount, EnterpriseDepartment,
    EnterpriseApp, EnterpriseAppPermission,
    EnterpriseDataset, EnterpriseDocument
)
from models.account import Account, TenantAccountRole
from models.model import App

logger = logging.getLogger(__name__)

# Cache configuration
PERMISSION_CACHE_KEY = "enterprise:perm:{account_id}:{resource_type}:{resource_id}"
PERMISSION_CACHE_TTL = 300  # 5 minutes

ScopeType = Literal["department", "company", "public", "specified"]


class PermissionService:
    """Enterprise permission service."""

    @classmethod
    def can_access_app(
        cls,
        account_id: str,
        app_id: str,
        use_cache: bool = True
    ) -> bool:
        """
        Check if user can access an app.

        Args:
            account_id: User account ID
            app_id: App ID
            use_cache: Whether to use permission cache

        Returns:
            True if user can access the app
        """
        # 1. Check cache
        if use_cache:
            cached = cls._get_cached_permission(account_id, "app", app_id)
            if cached is not None:
                return cached

        # 2. Get account and tenant info
        account = db.session.get(Account, account_id)
        if not account or not account.current_tenant:
            return False

        # 3. owner/admin bypass all restrictions
        if TenantAccountRole.is_privileged_role(account.current_role):
            result = True
        else:
            # 4. Get enterprise account
            enterprise_account = EnterpriseAccount.get_by_account_id(account_id)
            if not enterprise_account:
                result = True  # No enterprise restrictions
            else:
                result = cls._check_app_permission(
                    enterprise_account,
                    account,
                    app_id
                )

        # 5. Cache result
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
        """Check app permission for non-admin user."""

        # Check account status
        if enterprise_account.status != "enabled":
            return False

        # Get app extension
        enterprise_app = EnterpriseApp.get_by_app_id(app_id)
        if not enterprise_app:
            return True  # No enterprise restrictions

        # Check explicit permission
        if cls._is_explicitly_granted(enterprise_account.id, enterprise_app.id):
            return True

        # Check classification level
        # User can only access resources with level >= their level
        if enterprise_account.classification_level > enterprise_app.classification_level:
            return False

        # Check scope
        if enterprise_app.scope == "public":
            return True
        elif enterprise_app.scope == "company":
            return True
        elif enterprise_app.scope == "department":
            # Check if user is in creator's department
            creator_dept_id = cls._get_app_creator_department(app_id)
            if not creator_dept_id:
                return True
            return cls._is_in_department_or_subtree(
                enterprise_account.department_id,
                creator_dept_id
            )
        elif enterprise_app.scope == "specified":
            # Only explicit permissions allowed
            return False

        return False

    @classmethod
    def _is_explicitly_granted(
        cls,
        enterprise_account_id: str,
        enterprise_app_id: str
    ) -> bool:
        """Check if user has explicit permission grant."""
        enterprise_account = db.session.get(EnterpriseAccount, enterprise_account_id)
        if not enterprise_account:
            return False

        # Check direct account grant
        account_grant = db.session.query(EnterpriseAppPermission).filter(
            EnterpriseAppPermission.enterprise_app_id == enterprise_app_id,
            EnterpriseAppPermission.account_id == enterprise_account.account_id
        ).first()

        if account_grant:
            return True

        # Check department grant
        if enterprise_account.department_id:
            dept_grant = db.session.query(EnterpriseAppPermission).filter(
                EnterpriseAppPermission.enterprise_app_id == enterprise_app_id,
                EnterpriseAppPermission.department_id == enterprise_account.department_id
            ).first()

            if dept_grant:
                return True

        return False

    @classmethod
    def _get_app_creator_department(cls, app_id: str) -> str | None:
        """Get department of app creator."""
        app = db.session.get(App, app_id)
        if not app:
            return None

        enterprise_account = EnterpriseAccount.get_by_account_id(app.created_by)
        return enterprise_account.department_id if enterprise_account else None

    @classmethod
    def _is_in_department_or_subtree(
        cls,
        user_dept_id: str | None,
        target_dept_id: str | None
    ) -> bool:
        """Check if user department is in target department or subtree."""
        if not user_dept_id or not target_dept_id:
            return False

        if user_dept_id == target_dept_id:
            return True

        # Use materialized path for efficient subtree check
        user_dept = db.session.get(EnterpriseDepartment, user_dept_id)
        target_dept = db.session.get(EnterpriseDepartment, target_dept_id)

        if not user_dept or not target_dept:
            return False

        # Check if user's path starts with target's path
        return user_dept.path.startswith(target_dept.path)

    @classmethod
    def can_access_dataset(
        cls,
        account_id: str,
        dataset_id: str,
        use_cache: bool = True
    ) -> bool:
        """
        Check if user can access a dataset.

        Args:
            account_id: User account ID
            dataset_id: Dataset ID
            use_cache: Whether to use permission cache

        Returns:
            True if user can access the dataset
        """
        # Similar logic to can_access_app
        # Get account
        account = db.session.get(Account, account_id)
        if not account or not account.current_tenant:
            return False

        # owner/admin bypass
        if TenantAccountRole.is_privileged_role(account.current_role):
            return True

        # Get enterprise account
        enterprise_account = EnterpriseAccount.get_by_account_id(account_id)
        if not enterprise_account:
            return True  # No enterprise restrictions

        # Check status
        if enterprise_account.status != "enabled":
            return False

        # Get dataset extension
        enterprise_dataset = EnterpriseDataset.get_by_dataset_id(dataset_id)
        if not enterprise_dataset:
            return True  # No enterprise restrictions

        # Check classification level
        return enterprise_account.classification_level <= enterprise_dataset.calculated_level

    @classmethod
    def filter_accessible_apps(
        cls,
        account_id: str,
        app_ids: list[str]
    ) -> list[str]:
        """
        Filter list of app IDs to only accessible ones.

        Args:
            account_id: User account ID
            app_ids: List of app IDs to filter

        Returns:
            List of accessible app IDs
        """
        return [
            app_id for app_id in app_ids
            if cls.can_access_app(account_id, app_id)
        ]

    @classmethod
    def invalidate_cache(
        cls,
        account_id: str,
        resource_type: str,
        resource_id: str
    ) -> None:
        """
        Invalidate permission cache for a specific resource.

        Args:
            account_id: User account ID
            resource_type: Resource type (app/dataset)
            resource_id: Resource ID
        """
        cache_key = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        try:
            redis_client.delete(cache_key)
        except Exception as e:
            logger.warning(f"Failed to delete cache key {cache_key}: {e}")

    @classmethod
    def invalidate_user_cache(cls, account_id: str) -> None:
        """
        Invalidate all permission cache for a user.

        Args:
            account_id: User account ID
        """
        pattern = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type="*",
            resource_id="*"
        ).replace("*", "")

        try:
            keys = redis_client.keys(f"{pattern}*")
            if keys:
                redis_client.delete(*keys)
        except Exception as e:
            logger.warning(f"Failed to invalidate cache for user {account_id}: {e}")

    @classmethod
    def _get_cached_permission(
        cls,
        account_id: str,
        resource_type: str,
        resource_id: str
    ) -> bool | None:
        """Get permission from cache."""
        cache_key = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        try:
            cached = redis_client.get(cache_key)
            if cached is not None:
                return bool(int(cached))
        except Exception as e:
            logger.warning(f"Failed to get cache key {cache_key}: {e}")
        return None

    @classmethod
    def _set_cached_permission(
        cls,
        account_id: str,
        resource_type: str,
        resource_id: str,
        value: bool
    ) -> None:
        """Set permission in cache."""
        cache_key = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        try:
            redis_client.setex(cache_key, PERMISSION_CACHE_TTL, int(value))
        except Exception as e:
            logger.warning(f"Failed to set cache key {cache_key}: {e}")
```

**Step 4: 运行测试验证通过**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/services/test_permission_service.py -v`
Expected: `PASSED`

**Step 5: 提交**

```bash
git add api/extensions/enterprise/services/permission_service.py api/tests/unit_tests/extensions/enterprise/services/test_permission_service.py
git commit -m "feat: add PermissionService with access control logic"
```

---

### Task 10: 创建部门服务

**目标:** 实现部门管理服务

**Files:**
- Create: `api/extensions/enterprise/services/department_service.py`
- Create: `api/tests/unit_tests/extensions/enterprise/services/test_department_service.py`

**Step 1: 编写失败的测试**

```python
# api/tests/unit_tests/extensions/enterprise/services/test_department_service.py
"""
Tests for DepartmentService.
"""
import pytest
from extensions.enterprise.services.department_service import DepartmentService
from extensions.enterprise.models import EnterpriseDepartment
from extensions.enterprise.errors.exceptions import DepartmentNotFoundError


class TestDepartmentService:
    """Test DepartmentService."""

    def test_create_root_department(self, db_session):
        """Test creating a root department."""
        # Act
        dept = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="总公司"
        )

        # Assert
        assert dept.id is not None
        assert dept.name == "总公司"
        assert dept.parent_id is None
        assert dept.path == "/"
        assert dept.level == 0

    def test_create_child_department(self, db_session):
        """Test creating a child department."""
        # Arrange
        parent = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="总公司"
        )

        # Act
        child = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="研发部",
            parent_id=parent.id
        )

        # Assert
        assert child.parent_id == parent.id
        assert child.path == f"/{parent.id}/"
        assert child.level == 1

    def test_get_department_tree(self, db_session):
        """Test getting department tree."""
        # Arrange
        root = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="总公司"
        )

        child1 = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="研发部",
            parent_id=root.id
        )

        child2 = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="市场部",
            parent_id=root.id
        )

        # Act
        tree = DepartmentService.get_department_tree("tenant-1")

        # Assert
        assert len(tree) == 1
        assert tree[0]["name"] == "总公司"
        assert len(tree[0]["children"]) == 2
        child_names = {c["name"] for c in tree[0]["children"]}
        assert child_names == {"研发部", "市场部"}

    def test_is_in_department_or_subtree(self, db_session):
        """Test department subtree check."""
        # Arrange
        root = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="总公司"
        )

        child = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="研发部",
            parent_id=root.id
        )

        grandchild = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="前端组",
            parent_id=child.id
        )

        # Act & Assert
        assert DepartmentService.is_in_department_or_subtree(root.id, root.id) is True
        assert DepartmentService.is_in_department_or_subtree(child.id, root.id) is True
        assert DepartmentService.is_in_department_or_subtree(grandchild.id, root.id) is True
        assert DepartmentService.is_in_department_or_subtree(root.id, child.id) is False

    def test_update_department_name(self, db_session):
        """Test updating department name."""
        # Arrange
        dept = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="旧名称"
        )

        # Act
        updated = DepartmentService.update_department(
            dept.id,
            name="新名称"
        )

        # Assert
        assert updated.name == "新名称"

    def test_delete_department(self, db_session):
        """Test deleting a department."""
        # Arrange
        dept = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="待删除部门"
        )

        # Act
        DepartmentService.delete_department(dept.id)

        # Assert
        deleted = EnterpriseDepartment.query.get(dept.id)
        assert deleted is None

    def test_move_department(self, db_session):
        """Test moving a department to new parent."""
        # Arrange
        root1 = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="根部门1"
        )
        root2 = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="根部门2"
        )
        child = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="子部门",
            parent_id=root1.id
        )

        # Act
        updated = DepartmentService.update_department(
            child.id,
            parent_id=root2.id
        )

        # Assert
        assert updated.parent_id == root2.id
        assert updated.path == f"/{root2.id}/"
```

**Step 2: 运行测试验证失败**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/services/test_department_service.py -v`
Expected: `ImportError: cannot import name 'DepartmentService'`

**Step 3: 实现DepartmentService**

```python
# api/extensions/enterprise/services/department_service.py
"""
Department service for managing enterprise departments.
"""
import logging
import uuid
from typing import Any

from extensions.ext_database import db
from extensions.enterprise.models import EnterpriseDepartment
from extensions.enterprise.errors.exceptions import DepartmentNotFoundError, InvalidDepartmentMoveError

logger = logging.getLogger(__name__)


class DepartmentService:
    """Service for department management."""

    @classmethod
    def create_department(
        cls,
        tenant_id: str,
        name: str,
        parent_id: str | None = None,
        external_id: str | None = None,
        sort_order: int = 0
    ) -> EnterpriseDepartment:
        """
        Create a new department.

        Args:
            tenant_id: Tenant ID
            name: Department name
            parent_id: Parent department ID (None for root)
            external_id: External system ID
            sort_order: Sort order

        Returns:
            Created department

        Raises:
            DepartmentNotFoundError: If parent department not found
        """
        if parent_id:
            parent = db.session.get(EnterpriseDepartment, parent_id)
            if not parent:
                raise DepartmentNotFoundError(f"Parent department {parent_id} not found")

            level = parent.level + 1
            path = f"{parent.path}{parent_id}/"
        else:
            level = 0
            path = "/"

        dept = EnterpriseDepartment(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name=name,
            parent_id=parent_id,
            path=path,
            level=level,
            sort_order=sort_order,
            external_id=external_id
        )
        db.session.add(dept)
        db.session.commit()
        db.session.refresh(dept)

        return dept

    @classmethod
    def update_department(
        cls,
        department_id: str,
        name: str | None = None,
        parent_id: str | None = None,
        sort_order: int | None = None
    ) -> EnterpriseDepartment:
        """
        Update a department.

        Args:
            department_id: Department ID
            name: New name (optional)
            parent_id: New parent ID (optional)
            sort_order: New sort order (optional)

        Returns:
            Updated department

        Raises:
            DepartmentNotFoundError: If department not found
            InvalidDepartmentMoveError: If move is invalid
        """
        dept = db.session.get(EnterpriseDepartment, department_id)
        if not dept:
            raise DepartmentNotFoundError(f"Department {department_id} not found")

        if name is not None:
            dept.name = name

        if sort_order is not None:
            dept.sort_order = sort_order

        if parent_id is not None and parent_id != dept.parent_id:
            cls._move_department(dept, parent_id)

        db.session.commit()
        db.session.refresh(dept)
        return dept

    @classmethod
    def delete_department(cls, department_id: str) -> None:
        """
        Delete a department.

        Args:
            department_id: Department ID

        Raises:
            DepartmentNotFoundError: If department not found
            InvalidDepartmentMoveError: If department has children
        """
        dept = db.session.get(EnterpriseDepartment, department_id)
        if not dept:
            raise DepartmentNotFoundError(f"Department {department_id} not found")

        # Check for children
        children = db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.parent_id == department_id
        ).first()

        if children:
            raise InvalidDepartmentMoveError(
                "Cannot delete department with children. "
                "Move or delete children first."
            )

        db.session.delete(dept)
        db.session.commit()

    @classmethod
    def get_department(cls, department_id: str) -> EnterpriseDepartment:
        """
        Get a department by ID.

        Args:
            department_id: Department ID

        Returns:
            Department

        Raises:
            DepartmentNotFoundError: If department not found
        """
        dept = db.session.get(EnterpriseDepartment, department_id)
        if not dept:
            raise DepartmentNotFoundError(f"Department {department_id} not found")
        return dept

    @classmethod
    def get_department_tree(cls, tenant_id: str) -> list[dict[str, Any]]:
        """
        Get complete department tree for a tenant.

        Args:
            tenant_id: Tenant ID

        Returns:
            List of root departments with nested children
        """
        # Get all departments for tenant
        departments = db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.tenant_id == tenant_id
        ).order_by(EnterpriseDepartment.sort_order, EnterpriseDepartment.level).all()

        # Build dict for quick lookup
        dept_map = {}
        for dept in departments:
            dept_map[dept.id] = dept.to_dict(include_children=True)

        # Build tree structure
        tree = []
        for dept in departments:
            dept_dict = dept_map[dept.id]
            if dept.parent_id and dept.parent_id in dept_map:
                parent = dept_map[dept.parent_id]
                parent["children"].append(dept_dict)
            else:
                tree.append(dept_dict)

        return tree

    @classmethod
    def get_subtree_departments(cls, department_id: str) -> list[EnterpriseDepartment]:
        """
        Get all departments in subtree (including self).

        Args:
            department_id: Root department ID

        Returns:
            List of departments in subtree

        Raises:
            DepartmentNotFoundError: If department not found
        """
        dept = db.session.get(EnterpriseDepartment, department_id)
        if not dept:
            raise DepartmentNotFoundError(f"Department {department_id} not found")

        # Query using materialized path
        subtree = db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.path.like(f"{dept.path}%")
        ).order_by(EnterpriseDepartment.level).all()

        return subtree

    @classmethod
    def is_in_department_or_subtree(
        cls,
        user_department_id: str | None,
        target_department_id: str | None
    ) -> bool:
        """
        Check if user's department is in target department or its subtree.

        Args:
            user_department_id: User's department ID
            target_department_id: Target department ID

        Returns:
            True if user is in target or subtree
        """
        if not user_department_id or not target_department_id:
            return False

        if user_department_id == target_department_id:
            return True

        user_dept = db.session.get(EnterpriseDepartment, user_department_id)
        target_dept = db.session.get(EnterpriseDepartment, target_department_id)

        if not user_dept or not target_dept:
            return False

        # Check if user's path starts with target's path
        return user_dept.path.startswith(target_dept.path)

    @classmethod
    def _move_department(cls, dept: EnterpriseDepartment, new_parent_id: str | None) -> None:
        """
        Move department to new parent, updating all descendants.

        Args:
            dept: Department to move
            new_parent_id: New parent ID (None for root)

        Raises:
            DepartmentNotFoundError: If new parent not found
            InvalidDepartmentMoveError: If move would create cycle
        """
        # Check for invalid move (moving to own descendant)
        if new_parent_id:
            new_parent = db.session.get(EnterpriseDepartment, new_parent_id)
            if not new_parent:
                raise DepartmentNotFoundError(f"New parent department {new_parent_id} not found")

            # Check if new parent is a descendant
            if new_parent.path.startswith(f"{dept.path}{dept.id}/"):
                raise InvalidDepartmentMoveError(
                    "Cannot move department to its own descendant"
                )

            new_path = f"{new_parent.path}{new_parent.id}/"
            new_level = new_parent.level + 1
        else:
            new_path = "/"
            new_level = 0

        old_path = dept.path
        old_level = dept.level

        # Update current department
        dept.parent_id = new_parent_id
        dept.path = new_path
        dept.level = new_level

        # Update all descendants
        level_diff = new_level - old_level

        descendants = db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.path.like(f"{old_path}%"),
            EnterpriseDepartment.id != dept.id
        ).all()

        for descendant in descendants:
            # Replace old path prefix with new path
            descendant.path = descendant.path.replace(old_path, new_path, 1)
            descendant.level += level_diff
```

**Step 4: 运行测试验证通过**

Run: `cd api && uv run pytest tests/unit_tests/extensions/enterprise/services/test_department_service.py -v`
Expected: `PASSED`

**Step 5: 提交**

```bash
git add api/extensions/enterprise/services/department_service.py api/tests/unit_tests/extensions/enterprise/services/test_department_service.py
git commit -m "feat: add DepartmentService with tree management"
```

---

## 阶段三：控制器层（Controllers）

### Task 11: 创建部门管理API控制器

**目标:** 实现部门管理的API端点

**Files:**
- Create: `api/controllers/console/enterprise/__init__.py`
- Create: `api/controllers/console/enterprise/departments.py`
- Create: `api/tests/unit_tests/controllers/console/enterprise/test_departments.py`

**Step 1: 编写失败的测试**

```python
# api/tests/unit_tests/controllers/console/enterprise/test_departments.py
"""
Tests for department management API.
"""
import pytest
from flask import Flask


class TestDepartmentsAPI:
    """Test departments API endpoints."""

    def test_create_department(self, client, db_session, auth_token):
        """Test creating a department."""
        # Arrange
        headers = {"Authorization": f"Bearer {auth_token}"}
        payload = {
            "name": "研发部"
        }

        # Act
        response = client.post(
            "/console/api/enterprise/departments",
            json=payload,
            headers=headers
        )

        # Assert
        assert response.status_code == 200
        data = response.json
        assert data["name"] == "研发部"
        assert "id" in data

    def test_get_department_tree(self, client, db_session, auth_token):
        """Test getting department tree."""
        # Arrange
        headers = {"Authorization": f"Bearer {auth_token}"}

        # Create some departments
        client.post(
            "/console/api/enterprise/departments",
            json={"name": "总公司"},
            headers=headers
        )

        # Act
        response = client.get(
            "/console/api/enterprise/departments/tree",
            headers=headers
        )

        # Assert
        assert response.status_code == 200
        data = response.json
        assert len(data) >= 1

    def test_update_department(self, client, db_session, auth_token):
        """Test updating a department."""
        # Arrange
        headers = {"Authorization": f"Bearer {auth_token}"}

        # Create department
        create_response = client.post(
            "/console/api/enterprise/departments",
            json={"name": "旧名称"},
            headers=headers
        )
        dept_id = create_response.json["id"]

        # Act
        response = client.put(
            f"/console/api/enterprise/departments/{dept_id}",
            json={"name": "新名称"},
            headers=headers
        )

        # Assert
        assert response.status_code == 200
        assert response.json["name"] == "新名称"

    def test_delete_department(self, client, db_session, auth_token):
        """Test deleting a department."""
        # Arrange
        headers = {"Authorization": f"Bearer {auth_token}"}

        # Create department
        create_response = client.post(
            "/console/api/enterprise/departments",
            json={"name": "待删除"},
            headers=headers
        )
        dept_id = create_response.json["id"]

        # Act
        response = client.delete(
            f"/console/api/enterprise/departments/{dept_id}",
            headers=headers
        )

        # Assert
        assert response.status_code == 200

    def test_create_child_department(self, client, db_session, auth_token):
        """Test creating a child department."""
        # Arrange
        headers = {"Authorization": f"Bearer {auth_token}"}

        # Create parent
        parent_response = client.post(
            "/console/api/enterprise/departments",
            json={"name": "总公司"},
            headers=headers
        )
        parent_id = parent_response.json["id"]

        # Act
        response = client.post(
            "/console/api/enterprise/departments",
            json={"name": "研发部", "parent_id": parent_id},
            headers=headers
        )

        # Assert
        assert response.status_code == 200
        assert response.json["parent_id"] == parent_id
        assert response.json["level"] == 1
```

**Step 2: 运行测试验证失败**

Run: `cd api && uv run pytest tests/unit_tests/controllers/console/enterprise/test_departments.py -v`
Expected: `404 Not Found`

**Step 3: 实现部门API控制器**

```python
# api/controllers/console/enterprise/__init__.py
"""
Enterprise extension controllers for console API.
"""
from .departments import bp as departments_bp

__all__ = ["departments_bp"]
```

```python
# api/controllers/console/enterprise/departments.py
"""
Department management API controllers.
"""
from flask import Blueprint, request, jsonify
from werkzeug.exceptions import BadRequest, NotFound

from controllers.console.wraps import console_api_validate_request
from extensions.enterprise.services.department_service import DepartmentService
from extensions.enterprise.errors.exceptions import (
    DepartmentNotFoundError,
    InvalidDepartmentMoveError
)
from libs.login import current_account_with_tenant

bp = Blueprint("enterprise_departments", __name__, url_prefix="/console/api/enterprise/departments")


@bp.route("", methods=["POST"])
@console_api_validate_request
def create_department():
    """Create a new department."""
    # Get current tenant
    _, current_tenant_id = current_account_with_tenant()

    # Validate request
    data = request.get_json()
    if not data or not data.get("name"):
        raise BadRequest("Department name is required")

    name = data["name"]
    parent_id = data.get("parent_id")
    external_id = data.get("external_id")
    sort_order = data.get("sort_order", 0)

    # Create department
    try:
        department = DepartmentService.create_department(
            tenant_id=current_tenant_id,
            name=name,
            parent_id=parent_id,
            external_id=external_id,
            sort_order=sort_order
        )
    except DepartmentNotFoundError as e:
        raise NotFound(str(e))

    return jsonify(department.to_dict()), 201


@bp.route("/tree", methods=["GET"])
@console_api_validate_request
def get_department_tree():
    """Get complete department tree."""
    _, current_tenant_id = current_account_with_tenant()

    tree = DepartmentService.get_department_tree(current_tenant_id)
    return jsonify(tree), 200


@bp.route("/<department_id>", methods=["GET"])
@console_api_validate_request
def get_department(department_id: str):
    """Get department by ID."""
    try:
        department = DepartmentService.get_department(department_id)
        return jsonify(department.to_dict()), 200
    except DepartmentNotFoundError as e:
        raise NotFound(str(e))


@bp.route("/<department_id>", methods=["PUT"])
@console_api_validate_request
def update_department(department_id: str):
    """Update a department."""
    data = request.get_json() or {}

    try:
        department = DepartmentService.update_department(
            department_id=department_id,
            name=data.get("name"),
            parent_id=data.get("parent_id"),
            sort_order=data.get("sort_order")
        )
        return jsonify(department.to_dict()), 200
    except DepartmentNotFoundError as e:
        raise NotFound(str(e))
    except InvalidDepartmentMoveError as e:
        raise BadRequest(str(e))


@bp.route("/<department_id>", methods=["DELETE"])
@console_api_validate_request
def delete_department(department_id: str):
    """Delete a department."""
    try:
        DepartmentService.delete_department(department_id)
        return jsonify({"result": "success"}), 200
    except DepartmentNotFoundError as e:
        raise NotFound(str(e))
    except InvalidDepartmentMoveError as e:
        raise BadRequest(str(e))


@bp.route("", methods=["GET"])
@console_api_validate_request
def list_departments():
    """List all departments (flat list)."""
    _, current_tenant_id = current_account_with_tenant()

    from extensions.ext_database import db
    from extensions.enterprise.models import EnterpriseDepartment

    departments = db.session.query(EnterpriseDepartment).filter(
        EnterpriseDepartment.tenant_id == current_tenant_id
    ).order_by(EnterpriseDepartment.sort_order).all()

    return jsonify([dept.to_dict() for dept in departments]), 200
```

**Step 4: 注册蓝图到主应用**

需要在Dify的主应用注册这个蓝图。查看现有结构：

```python
# 在 api/controllers/console/__init__.py 或类似文件中添加
from controllers.console.enterprise import departments_bp

app.register_blueprint(departments_bp)
```

**Step 5: 运行测试验证通过**

Run: `cd api && uv run pytest tests/unit_tests/controllers/console/enterprise/test_departments.py -v`
Expected: `PASSED`

**Step 6: 提交**

```bash
git add api/controllers/console/enterprise/ api/tests/unit_tests/controllers/console/enterprise/
git commit -m "feat: add departments management API endpoints"
```

---

## 实施计划摘要

以上是实施计划的**阶段一到阶段三**的详细任务，涵盖：

1. **阶段一：数据库层** - 8个任务，创建所有模型和迁移脚本
2. **阶段二：服务层** - 2个任务，实现权限和部门管理服务
3. **阶段三：控制器层** - 1个任务，实现部门管理API

### 剩余任务（将在后续继续添加）：

4. **阶段四：用户同步服务** - SyncService实现
5. **阶段五：前端组件** - React组件和Hooks
6. **阶段六：集成测试** - 端到端测试
7. **阶段七：部署和文档** - 部署脚本和用户文档

每个任务都遵循TDD原则：
1. 编写失败的测试
2. 运行测试确认失败
3. 实现最小可行代码
4. 运行测试确认通过
5. 提交代码

---

**预计工作量统计：**
- 总任务数：约30-40个
- 每个任务：2-5分钟
- 总时间：约2-4小时（纯编码时间）

**关键里程碑：**
- ✅ Task 0-7: 数据库模型完成
- ✅ Task 8: 数据库迁移完成
- ✅ Task 9-10: 核心服务完成
- ✅ Task 11: API控制器开始
- ⏳ Task 12+: 前端和集成测试

---

> **For Claude:** 当准备执行此计划时，请使用 **superpowers:executing-plans** 或 **superpowers:subagent-driven-development** 技能按任务逐个实施。
