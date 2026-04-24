import ast
import numpy as np
import numpy.fft as fft
import pandas as pd
import torch
from torch.utils.data import Dataset


RISK_META_COLUMNS = [
    'Start_Date',
    'End_Date',
    'Prediction_Date',
    'Stock',
    'Next_Return',
    'Future_5D_Return',
    'Future_5D_Volatility',
    'Future_5D_MDD',
    'Return_Label',
    'Risk_Label',
]


class StockSequenceDataset(Dataset):
    def __init__(
        self,
        csv_path,
        split='train',
        train_ratio=0.7,
        val_ratio=0.15,
        stocks=None,
        normalize=True,
        add_noise=False,
        freq_components=5,
        label_col='Risk_Label',
    ):
        df = pd.read_csv(csv_path)
        if stocks is not None:
            df = df[df['Stock'].isin(stocks)].reset_index(drop=True)

        if label_col not in df.columns:
            raise ValueError(f'label column {label_col} not found in dataset')

        self.label_col = label_col
        self.stock_order = sorted(df['Stock'].unique().tolist())
        self.num_stocks = len(self.stock_order)
        self.normalize = normalize
        self.add_noise = add_noise
        self.freq_components = freq_components

        def safe_parse(seq_str):
            try:
                if not isinstance(seq_str, str):
                    raise ValueError('Sequence is not a string')
                seq = np.array(ast.literal_eval(seq_str.replace('nan', '0.0')), dtype=np.float32)
                if seq.shape != (30, 10):
                    raise ValueError(f'unexpected shape {seq.shape}')
                return seq
            except Exception:
                return np.zeros((30, 10), dtype=np.float32)

        df = df.sort_values(['Start_Date', 'Stock']).reset_index(drop=True)
        grouped_samples = []
        grouped_meta = []
        for start_date, grp in df.groupby('Start_Date', sort=True):
            grp = grp.set_index('Stock')
            if any(stock not in grp.index for stock in self.stock_order):
                continue
            ordered = grp.loc[self.stock_order].reset_index()
            seqs = np.stack([safe_parse(v) for v in ordered['Sequence'].tolist()], axis=0)
            labels = ordered[self.label_col].to_numpy(dtype=np.float32)
            meta = ordered[[c for c in RISK_META_COLUMNS if c in ordered.columns]].copy()
            meta['label_col'] = self.label_col
            grouped_samples.append((seqs, labels))
            grouped_meta.append(meta)

        total = len(grouped_samples)
        train_end = int(total * train_ratio)
        val_end = int(total * (train_ratio + val_ratio))

        if split == 'train':
            selected_samples = grouped_samples[:train_end]
            selected_meta = grouped_meta[:train_end]
        elif split == 'val':
            selected_samples = grouped_samples[train_end:val_end]
            selected_meta = grouped_meta[train_end:val_end]
        else:
            selected_samples = grouped_samples[val_end:]
            selected_meta = grouped_meta[val_end:]

        self.seq = [item[0] for item in selected_samples]
        self.label = [item[1] for item in selected_samples]
        self.group_meta = selected_meta

    def __len__(self):
        return len(self.seq)

    def _augment_sequence(self, seq):
        seq = seq.copy()
        stock_features = []
        for stock_seq in seq:
            if self.freq_components > 0:
                freq_features = []
                for f in range(stock_seq.shape[1]):
                    fft_vals = np.abs(fft.fft(stock_seq[:, f]))[:self.freq_components]
                    freq_features.append(fft_vals)
                freq_features = np.concatenate(freq_features)
                stock_seq = np.concatenate([stock_seq, np.tile(freq_features, (stock_seq.shape[0], 1))], axis=1)

            if self.normalize:
                for f in range(stock_seq.shape[1]):
                    mean = np.mean(stock_seq[:, f])
                    std = np.std(stock_seq[:, f])
                    if std > 0:
                        stock_seq[:, f] = (stock_seq[:, f] - mean) / std
                    else:
                        stock_seq[:, f] = stock_seq[:, f] - mean

            if self.add_noise:
                stock_seq = stock_seq + np.random.normal(0, 0.05, stock_seq.shape)

            stock_features.append(stock_seq.astype(np.float32))
        return np.stack(stock_features, axis=0)

    def __getitem__(self, idx):
        seq = self._augment_sequence(self.seq[idx])
        label = self.label[idx].copy()
        meta = {key: list(value) for key, value in self.group_meta[idx].to_dict(orient='list').items()}
        return (
            torch.tensor(seq, dtype=torch.float32),
            torch.tensor(label, dtype=torch.float32),
            meta,
        )

    def flattened_metadata(self):
        if not self.group_meta:
            return pd.DataFrame()
        return pd.concat(self.group_meta, ignore_index=True)

    def positive_ratio(self):
        if not self.label:
            return 0.0
        labels = np.concatenate([arr.reshape(-1) for arr in self.label])
        return float(labels.mean())
