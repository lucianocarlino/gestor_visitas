from typing import Annotated
from fastapi import Depends
from sqlalchemy.orm import Session

from app.crud.audit_crud import AuditRepository
from app.crud.calibrador_crud import CalibradorRepository, SistemaCalibradorRepository
from app.crud.empaque_crud import EmpaqueRepository
from app.crud.consumable_crud import ConsumableRepository
from app.crud.machine_crud import MachineRepository
from app.crud.operation_crud import OperationRepository
from app.crud.technician_crud import TechnicianRepository
from app.crud.visit_crud import VisitsRepository
from app.db.session import get_db_session
from app.services.audit_service import AuditService
from app.services.calibrador_service import CalibradorService
from app.services.consumable_service import ConsumableService

from app.services.empaque_service import EmpaqueService
from app.services.machine_service import MachineService
from app.services.operation_service import OperationService
from app.services.system_service import SystemService
from app.services.technician_service import TechnicianService
from app.services.visit_service import VisitService



def get_empaque_service(session: Annotated[Session, Depends(get_db_session)]) -> EmpaqueService:
    repository = EmpaqueRepository(session)
    machine_repository = MachineRepository(session)
    return EmpaqueService(repository=repository, machines_repository=machine_repository)

def get_machine_service(session: Annotated[Session, Depends(get_db_session)]) -> MachineService:
    repository = MachineRepository(session)
    location_repository = EmpaqueRepository(session)
    operation_repository = OperationRepository(session)
    return MachineService(repository=repository, location_repository=location_repository, operation_repository=operation_repository)

def get_operation_service(session: Annotated[Session, Depends(get_db_session)]) -> OperationService:
    repository = OperationRepository(session)
    technician_repository = TechnicianRepository(session)
    empaques_repository = EmpaqueRepository(session)
    machines_repository = MachineRepository(session)
    consumable_repository = ConsumableRepository(session)
    return OperationService(repository=repository, technician_repository=technician_repository, empaques_repository=empaques_repository, machines_repository=machines_repository, consumable_repository=consumable_repository)

def get_consumable_service(session: Annotated[Session, Depends(get_db_session)]) -> ConsumableService:
    repository = ConsumableRepository(session)
    return ConsumableService(repository=repository)

def get_technician_service(session: Annotated[Session, Depends(get_db_session)]) -> TechnicianService:
    repository = TechnicianRepository(session)
    visitas_repository = VisitsRepository(session)
    operations_repository = OperationRepository(session)
    return TechnicianService(repository=repository, visitas_repository=visitas_repository, operations_repository=operations_repository)

def get_system_service(session: Annotated[Session, Depends(get_db_session)]) -> SystemService:
    technician_repository = TechnicianRepository(session)
    return SystemService(technician_repository=technician_repository)

def get_audit_service(session: Annotated[Session, Depends(get_db_session)]) -> AuditService:
    repository = AuditRepository(session)
    return AuditService(repository=repository)

def get_visit_service(session: Annotated[Session, Depends(get_db_session)]) -> VisitService:
    visitas_repository = VisitsRepository(session)
    empaque_repository = EmpaqueRepository(session)
    sistema_repository = SistemaCalibradorRepository(session)
    return VisitService(
        visitas_repository=visitas_repository,
        empaque_repository=empaque_repository,
        sistema_repository=sistema_repository,
    )

def get_calibrador_service(session: Annotated[Session, Depends(get_db_session)]) -> CalibradorService:
    repository = CalibradorRepository(session)
    sistema_repository = SistemaCalibradorRepository(session)
    empaque_repository = EmpaqueRepository(session)
    return CalibradorService(
        repository=repository,
        sistema_repository=sistema_repository,
        empaque_repository=empaque_repository,
    )

EmpaqueServiceDependency = Annotated[EmpaqueService, Depends(get_empaque_service)]
MachineServiceDependency = Annotated[MachineService, Depends(get_machine_service)]
OperationServiceDependency = Annotated[OperationService, Depends(get_operation_service)]
ConsumableServiceDependency = Annotated[ConsumableService, Depends(get_consumable_service)]
TechnicianServiceDependency = Annotated[TechnicianService, Depends(get_technician_service)]
SystemServiceDependency = Annotated[SystemService, Depends(get_system_service)]
AuditServiceDependency = Annotated[AuditService, Depends(get_audit_service)]
VisitServiceDependency = Annotated[VisitService, Depends(get_visit_service)]
CalibradorServiceDependency = Annotated[CalibradorService, Depends(get_calibrador_service)]