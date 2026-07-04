import asyncio
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, WhiteKernel
from sklearn.preprocessing import StandardScaler

from app.models.discovery import DiscoveryLoop, Iteration, Experiment, Result
from app.services.molecule_generator import MoleculeGenerator
from app.services.property_predictor import PropertyPredictor
from app.worker.tasks import run_experiment

class AutonomousDiscoveryLoop:
    def __init__(self, db: AsyncSession, loop_id: int):
        self.db = db
        self.loop_id = loop_id
        self.generator = MoleculeGenerator()
        self.predictor = PropertyPredictor()

        # GP for Surrogate Model
        kernel = 1.0 * RBF(length_scale=1.0) + WhiteKernel(noise_level=1)
        self.gp = GaussianProcessRegressor(kernel=kernel, normalize_y=True)
        self.scaler = StandardScaler()

    async def get_loop(self):
        result = await self.db.execute(select(DiscoveryLoop).where(DiscoveryLoop.id == self.loop_id))
        return result.scalars().first()

    async def run_cycle(self, cycle_number: int):
        loop = await self.get_loop()
        if loop.status != "running":
            return

        iteration = Iteration(
            loop_id=self.loop_id,
            cycle_number=cycle_number,
            strategy="UCB_Exploration_Exploitation"
        )
        self.db.add(iteration)
        await self.db.commit()
        await self.db.refresh(iteration)

        # 1. Generate Candidates
        candidates = self.generator.generate(100)

        # 2. Filter & Predict
        valid_candidates = []
        for smiles in candidates:
            if self.generator.is_drug_like(smiles):
                pred = self.predictor.predict(smiles)
                if pred:
                    valid_candidates.append({
                        "smiles": smiles,
                        "pred": pred,
                        "features": self.predictor._compute_descriptors(smiles)
                    })

        if not valid_candidates:
            return

        # 3. UCB Selection via Surrogate Model
        # Load historical results to train GP
        results_stmt = select(Result).join(Experiment).join(Iteration).where(Iteration.loop_id == self.loop_id)
        res = await self.db.execute(results_stmt)
        historical_results = res.scalars().all()

        selected_smiles = []
        if len(historical_results) > 5:
            # Train GP
            X_train = []
            y_train = []
            for r in historical_results:
                stmt = select(Experiment).where(Experiment.id == r.experiment_id)
                exp = (await self.db.execute(stmt)).scalars().first()
                if exp:
                    feat = self.predictor._compute_descriptors(exp.molecule_smiles)
                    if feat is not None:
                        X_train.append(feat)
                        # Assume optimizing logS for demo
                        y_train.append(r.simulated_ground_truth.get("logS", 0))

            if X_train:
                X_train = self.scaler.fit_transform(np.array(X_train))
                self.gp.fit(X_train, np.array(y_train))

                # Predict on candidates using GP
                X_cand = np.array([c["features"] for c in valid_candidates])
                X_cand_scaled = self.scaler.transform(X_cand)
                mu, sigma = self.gp.predict(X_cand_scaled, return_std=True)

                # Calculate UCB (kappa = 2.5)
                kappa = 2.5
                ucb_scores = mu + kappa * sigma

                # Get top 10
                top_indices = np.argsort(ucb_scores)[-10:]
                selected_smiles = [valid_candidates[i]["smiles"] for i in top_indices]
        else:
            # Fallback to random if not enough data
            np.random.shuffle(valid_candidates)
            selected_smiles = [c["smiles"] for c in valid_candidates[:10]]

        iteration.molecules_tested = len(selected_smiles)
        await self.db.commit()

        # 4. Queue Experiments
        experiment_tasks = []
        for smiles in selected_smiles:
            exp = Experiment(
                iteration_id=iteration.id,
                molecule_smiles=smiles,
                status="pending"
            )
            self.db.add(exp)
            await self.db.commit()
            await self.db.refresh(exp)

            # Dispatch to celery
            task = run_experiment.apply_async(
                args=[exp.id, smiles],
                queue="experiments"
            )
            experiment_tasks.append((exp.id, task))

        # 5. Wait for results (Polling Celery)
        completed = False
        while not completed:
            all_done = True
            for exp_id, task in experiment_tasks:
                if not task.ready():
                    all_done = False
                    break

            if all_done:
                completed = True
            else:
                await asyncio.sleep(5) # Poll every 5s

        # Process Results
        best_score = float('-inf')
        best_smiles = None

        for exp_id, task in experiment_tasks:
            result_data = task.get()

            # Update Experiment status
            stmt = select(Experiment).where(Experiment.id == exp_id)
            exp = (await self.db.execute(stmt)).scalars().first()
            if exp:
                exp.status = result_data["status"]

                if result_data["status"] == "completed":
                    # Save Result
                    res = Result(
                        experiment_id=exp.id,
                        predicted_properties=result_data["predicted_properties"],
                        simulated_ground_truth=result_data["simulated_ground_truth"],
                        uncertainty=result_data["uncertainty"]
                    )
                    self.db.add(res)

                    score = result_data["simulated_ground_truth"].get("logS", 0)
                    if score > best_score:
                        best_score = score
                        best_smiles = exp.molecule_smiles

        iteration.best_score = best_score
        iteration.best_molecule_smiles = best_smiles
        await self.db.commit()

async def start_autonomous_loop(db: AsyncSession, loop_id: int, max_cycles: int = 5):
    loop = AutonomousDiscoveryLoop(db, loop_id)
    for cycle in range(1, max_cycles + 1):
        # Refresh loop status
        loop_status = await loop.get_loop()
        if loop_status.status != "running":
            break
        await loop.run_cycle(cycle)

    loop_status = await loop.get_loop()
    if loop_status.status == "running":
        loop_status.status = "completed"
        await db.commit()
