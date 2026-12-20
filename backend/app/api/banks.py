from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.database.seed import seed_reference_data
from app.integrations.aa_adapter import DEMO_INSTITUTIONS, AccountAggregatorAdapter
from app.models.entities import BankInstitution, User

router = APIRouter(prefix="/api/banks", tags=["Account Aggregator Bank Discovery"])


@router.get("/discover")
def discover_banks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    seed_reference_data(db)
    institutions = db.query(BankInstitution).filter(BankInstitution.aa_supported == True).all()
    meta_map = {i["fip_id"]: i for i in DEMO_INSTITUTIONS}
    items = [
        {
            "id": inst.id,
            "fip_id": inst.fip_id,
            "name": inst.name,
            "short_code": inst.short_code,
            "logo_color": inst.logo_color,
            "aa_supported": inst.aa_supported,
            "is_simulated": inst.is_simulated,
            "supported_fi_types": inst.supported_fi_types,
            "sample_accounts": meta_map.get(inst.fip_id, {}).get("sample_accounts", []),
        }
        for inst in institutions
    ]
    return {
        "provider": AccountAggregatorAdapter.get_provider_name(),
        "is_simulated": AccountAggregatorAdapter.is_simulated(),
        "notice": "DEMO DATA – Simulated Account Aggregator institution discovery. PAN verification alone does not automatically grant access to bank accounts; each institution requires explicit Account Aggregator discovery and consent.",
        "institutions": items,
    }
