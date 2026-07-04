import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Descriptors, AllChem
from rdkit.Chem import RDConfig
import os
import sys
sys.path.append(os.path.join(RDConfig.RDContribDir, 'SA_Score'))
try:
    import sascorer
except ImportError:
    sascorer = None

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error
import joblib

class PropertyPredictor:
    def __init__(self, model_path="model.joblib"):
        self.model_path = model_path
        self.rf = None
        if os.path.exists(self.model_path):
            self.rf = joblib.load(self.model_path)

    def _compute_descriptors(self, smiles: str):
        mol = Chem.MolFromSmiles(smiles)
        if not mol:
            return None

        # Morgan Fingerprints (1024 bits)
        fp = AllChem.GetMorganFingerprintAsBitVect(mol, radius=2, nBits=1024)
        fp_array = np.zeros((1,))
        from rdkit.DataStructs import ConvertToNumpyArray
        ConvertToNumpyArray(fp, fp_array)

        # Additional Descriptors
        mw = Descriptors.MolWt(mol)
        logp = Descriptors.MolLogP(mol)
        hbd = Descriptors.NumHDonors(mol)
        hba = Descriptors.NumHAcceptors(mol)
        tpsa = Descriptors.TPSA(mol)

        return np.concatenate([fp_array, [mw, logp, hbd, hba, tpsa]])

    def predict(self, smiles: str):
        if not self.rf:
            raise ValueError("Model not loaded or trained")

        features = self._compute_descriptors(smiles)
        if features is None:
            return None

        features = features.reshape(1, -1)

        # Prediction
        pred = self.rf.predict(features)[0]

        # Uncertainty (std deviation across trees)
        preds = np.array([tree.predict(features)[0] for tree in self.rf.estimators_])
        std = np.std(preds)

        # Compute SAScore if available
        sa_score = None
        mol = Chem.MolFromSmiles(smiles)
        if mol and sascorer:
            sa_score = sascorer.calculateScore(mol)

        return {
            "predicted_value": float(pred),
            "confidence_interval": [float(pred - 1.96*std), float(pred + 1.96*std)],
            "uncertainty": float(std),
            "sa_score": float(sa_score) if sa_score else None
        }

    def train(self, data: pd.DataFrame, target_col: str):
        # data should have 'smiles' and target_col
        features = []
        targets = []
        for _, row in data.iterrows():
            f = self._compute_descriptors(row['smiles'])
            if f is not None:
                features.append(f)
                targets.append(row[target_col])

        X = np.array(features)
        y = np.array(targets)

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        self.rf = RandomForestRegressor(n_estimators=100, random_state=42)
        self.rf.fit(X_train, y_train)

        y_pred = self.rf.predict(X_test)
        mse = mean_squared_error(y_test, y_pred)

        joblib.dump(self.rf, self.model_path)
        return mse
