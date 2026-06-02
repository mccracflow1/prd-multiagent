import sys
sys.path.insert(0, '.')

# Test ADRService with the fixed lazy property
from backend.services.base import CRUDBase
from backend.models.domain import ADR

class ADRServiceTest(CRUDBase[ADR]):
    pass

svc = ADRServiceTest()
print('ADRServiceTest.model:', svc.model)

# Test the singleton
from backend.services.adr import adr_service
print('adr_service.model:', adr_service.model)

print('SUCCESS!')
