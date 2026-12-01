import pandas as pd

etr = pd.read_csv(
    "data/raw/ods/etr.csv",
    header=None,
    usecols=[0, 1, 2, 3],
    names=["code", "name", "region", "hlhg"],
)
print(etr[etr.code.isin(["RWE", "RNQ", "RNS", "RX1", "RK5", "RWD"])])
print((etr.region == "Y60").sum(), "trusts in Midlands")
