from sqlalchemy import Column, Integer, String, Float, JSON, ForeignKey, DateTime
from sqlalchemy.sql import func
from app.core.database import Base

class DiscoveryLoop(Base):
    __tablename__ = "discovery_loops"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    status = Column(String, default="pending")  # pending, running, completed, failed
    target_properties = Column(JSON)
    created_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)

class Iteration(Base):
    __tablename__ = "iterations"
    id = Column(Integer, primary_key=True, index=True)
    loop_id = Column(Integer, ForeignKey("discovery_loops.id"))
    cycle_number = Column(Integer)
    strategy = Column(String)
    molecules_tested = Column(Integer, default=0)
    best_molecule_smiles = Column(String, nullable=True)
    best_score = Column(Float, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

class Experiment(Base):
    __tablename__ = "experiments"
    id = Column(Integer, primary_key=True, index=True)
    iteration_id = Column(Integer, ForeignKey("iterations.id"))
    molecule_smiles = Column(String, nullable=False)
    status = Column(String, default="pending") # pending, running, completed, failed
    priority = Column(Float, default=0.0)
    created_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)

class Result(Base):
    __tablename__ = "results"
    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"))
    predicted_properties = Column(JSON)
    simulated_ground_truth = Column(JSON)
    uncertainty = Column(JSON, nullable=True)
