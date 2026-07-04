from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from pydantic import BaseModel

from app.core.database import get_db
from app.models.discovery import DiscoveryLoop, Iteration
from app.models.user import User
from app.api.endpoints.auth import get_current_user
from app.services.discovery_loop import start_autonomous_loop

router = APIRouter()

class LoopStartReq(BaseModel):
    project_id: int
    target_properties: dict
    max_cycles: int = 5

@router.post("/start")
async def start_loop(
    req: LoopStartReq,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    loop = DiscoveryLoop(
        project_id=req.project_id,
        target_properties=req.target_properties,
        status="running"
    )
    db.add(loop)
    await db.commit()
    await db.refresh(loop)

    # We create a new DB session for the background task
    from app.core.database import AsyncSessionLocal
    async def bg_loop(l_id, m_cycles):
        async with AsyncSessionLocal() as session:
            await start_autonomous_loop(session, l_id, m_cycles)

    background_tasks.add_task(bg_loop, loop.id, req.max_cycles)
    return {"id": loop.id, "status": "started"}

@router.get("/{id}/status")
async def get_loop_status(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(DiscoveryLoop).where(DiscoveryLoop.id == id))
    loop = result.scalars().first()
    if not loop:
        raise HTTPException(status_code=404, detail="Loop not found")

    iterations = await db.execute(select(Iteration).where(Iteration.loop_id == id).order_by(Iteration.cycle_number.desc()))
    iters = iterations.scalars().all()

    return {
        "id": loop.id,
        "status": loop.status,
        "cycle_number": iters[0].cycle_number if iters else 0,
        "best_molecule": iters[0].best_molecule_smiles if iters else None,
        "best_score": iters[0].best_score if iters else None
    }

@router.get("/{id}/results")
async def get_loop_results(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(DiscoveryLoop).where(DiscoveryLoop.id == id))
    loop = result.scalars().first()
    if not loop:
        raise HTTPException(status_code=404, detail="Loop not found")

    iterations = await db.execute(select(Iteration).where(Iteration.loop_id == id))
    iters = iterations.scalars().all()

    return {
        "id": loop.id,
        "status": loop.status,
        "iterations": [
            {
                "cycle": i.cycle_number,
                "best_score": i.best_score,
                "best_smiles": i.best_molecule_smiles,
                "molecules_tested": i.molecules_tested
            } for i in iters
        ]
    }
