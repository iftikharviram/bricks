from sqlalchemy import event
from sqlalchemy.orm import Session, with_loader_criteria

from app.core.auth import current_tenant_id
from app.models.tenant import TenantScopedMixin


def _tenant_classes():
    return [
        mapper.class_
        for mapper in Base.registry.mappers
        if issubclass(mapper.class_, TenantScopedMixin)
    ]


# Importing Base lazily avoids a circular import during model registration.
from app.core.database import Base  # noqa: E402


@event.listens_for(Session, "before_flush")
def assign_tenant_on_create(session, flush_context, instances):
    tenant_id = session.info.get("tenant_id") or current_tenant_id()
    if tenant_id is None:
        return
    for obj in session.new:
        if isinstance(obj, TenantScopedMixin) and getattr(obj, "tenant_id", None) is None:
            obj.tenant_id = tenant_id


@event.listens_for(Session, "do_orm_execute")
def apply_tenant_filter(execute_state):
    tenant_id = execute_state.session.info.get("tenant_id") or current_tenant_id()
    if tenant_id is None or not execute_state.is_select:
        return
    options = [
        with_loader_criteria(
            cls,
            lambda entity: entity.tenant_id == tenant_id,
            include_aliases=True,
            track_closure_variables=True,
        )
        for cls in _tenant_classes()
    ]
    execute_state.statement = execute_state.statement.options(*options)
