from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Optional
from pydantic import BaseModel

from app.core.database import get_db
from app.models.discovery import Experiment, Result
from app.models.user import User
from app.api.endpoints.auth import get_current_user
from app.worker.tasks import run_experiment

router = APIRouter()

class ExperimentCreate(BaseModel):
    molecule_smiles: str
    iteration_id: Optional[int] = None
    priority: float = 0.0

@router.post("/queue")
async def queue_experiment(
    exp_in: ExperimentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    experiment = Experiment(
        molecule_smiles=exp_in.molecule_smiles,
        iteration_id=exp_in.iteration_id,
        priority=exp_in.priority,
        status="pending"
    )
    db.add(experiment)
    await db.commit()
    await db.refresh(experiment)

    # Queue task
    run_experiment.apply_async(
        args=[experiment.id, experiment.molecule_smiles],
        queue="experiments"
    )

    return {"id": experiment.id, "status": "queued"}

@router.get("/{id}")
async def get_experiment(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Experiment).where(Experiment.id == id))
    exp = result.scalars().first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    res = await db.execute(select(Result).where(Result.experiment_id == id))
    exp_result = res.scalars().first()

    return {
        "id": exp.id,
        "molecule_smiles": exp.molecule_smiles,
        "status": exp.status,
        "priority": exp.priority,
        "result": exp_result
    }

@router.get("/")
async def list_experiments(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Experiment).offset(skip).limit(limit))
    experiments = result.scalars().all()
    return experiments
