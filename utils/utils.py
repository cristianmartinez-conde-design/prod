import pandas as pd

def get_unit_from_dataframe(df: pd.DataFrame) -> str:
    if df.empty:
        return ''
    unit = df['unidad'].iloc[0]
    return '' if unit is None else unit
