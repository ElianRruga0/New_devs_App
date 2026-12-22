import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Dict, Any, List, Optional
from app.services.cache import get_revenue_summary
from app.services.reservations import list_properties
from app.core.auth import authenticate_request as get_current_user
from app.models.auth import AuthenticatedUser

router = APIRouter()
logger = logging.getLogger(__name__)

def get_current_tenant(current_user: AuthenticatedUser = Depends(get_current_user)) -> str:
    if not current_user.tenant_id:
        raise HTTPException(status_code=403, detail="User is not assigned to a tenant")
    return current_user.tenant_id

@router.get("/dashboard/properties")
async def get_dashboard_properties(tenant_id: str = Depends(get_current_tenant)) -> List[Dict[str, Any]]:
    try:
        return await list_properties(tenant_id)
    except Exception:
        logger.exception(f"Failed to list properties (tenant: {tenant_id})")
        raise HTTPException(status_code=503, detail="Property data is temporarily unavailable")

@router.get("/dashboard/summary")
async def get_dashboard_summary(
    property_id: str,
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = Query(None, ge=2000, le=2100),
    tenant_id: str = Depends(get_current_tenant)
) -> Dict[str, Any]:
    
    if (month is None) != (year is None):
        raise HTTPException(status_code=422, detail="month and year must be provided together")
    
    try:
        revenue_data = await get_revenue_summary(property_id, tenant_id, month, year)
    except Exception:
        # Report the failure: a wrong revenue figure is worse than no figure.
        logger.exception(f"Failed to load revenue for {property_id} (tenant: {tenant_id})")
        raise HTTPException(status_code=503, detail="Revenue data is temporarily unavailable")
    
    if revenue_data is None:
        raise HTTPException(status_code=404, detail="Property not found")
    
    return {
        "property_id": revenue_data['property_id'],
        "total_revenue": revenue_data['total'],  # Decimal string, so no precision is lost in JSON
        "currency": revenue_data['currency'],
        "reservations_count": revenue_data['count']
    }
