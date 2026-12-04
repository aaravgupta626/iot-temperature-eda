# Original run — saved outputs (2020/2021)

These are the outputs saved in the original notebook (`167`, run in 2020–2021),
transcribed verbatim from the notebook file by script — no hand copying.
They are the record of what the original analysis reported, **including the
results that the date-parsing bug corrupted** (see README.md). They are kept
here so the correction can be checked against the original, not hidden.

## Dataset shape and completeness

```
Cell 11 — `df.tail()` (last rows of the raw file, unsorted):
                                        id  room_id/id  ... temp  out/in
97601   __export__.temp_log_91076_7fbd08ca  Room Admin  ...   31      In
97602  __export__.temp_log_147733_62c03f31  Room Admin  ...   31      In
97603  __export__.temp_log_100386_84093a68  Room Admin  ...   31      In
97604  __export__.temp_log_123297_4d8e690b  Room Admin  ...   31      In
97605  __export__.temp_log_133741_32958703  Room Admin  ...   31      In

[5 rows x 5 columns]
Cell 14 — missing values (all zero):
id            0
room_id/id    0
noted_date    0
temp          0
out/in        0
dtype: int64
Cell 18 — after dropping the ID columns: [97,606 rows x 3 columns]
First rows (raw order): 08-12-2018 09:30, 29 °C, In; last rows: 28-07-2018 07:06, 31 °C, In
```

## Monthly aggregates (cell 41)

`df.groupby(['out/in','Month']).agg({'temp': ('mean','std','min','max')})`

```
                   temp                  
                   mean       std min max
out/in Month                             
In     1      30.453608  0.979164  29  32
       2      31.140625  0.709733  30  32
       3      31.529971  1.515772  21  33
       4      29.661765  2.009374  23  33
       5      28.953125  2.347744  24  32
       6      27.247826  1.222209  24  31
       7      29.307531  1.378577  25  33
       8      30.016548  1.034190  29  33
       9      30.345297  2.159701  24  41
       10     30.738145  1.759304  22  36
       11     31.816949  2.536485  25  36
       12     30.696861  2.468175  27  35
Out    1      39.427131  3.585772  34  48
       2      39.220067  3.530406  31  48
       3      33.494239  4.782974  28  49
       4      35.294334  5.367144  27  49
       5      38.978982  3.656727  24  48
       6      31.506024  4.740639  24  42
       7      35.295850  2.982437  25  41
       8      32.452070  3.001888  29  42
       9      36.396150  7.760901  26  51
       10     37.945394  4.702964  25  50
       11     34.280652  5.409933  26  49
       12     30.327899  4.519029  26  49```

## Hottest day per month (cell 48) — as originally computed

```
Month: 1 , Hottest Day: 12 , Temperature: 48 

Month: 2 , Hottest Day: 12 , Temperature: 48 

Month: 3 , Hottest Day: 12 , Temperature: 49 

Month: 4 , Hottest Day: 12 , Temperature: 49 

Month: 5 , Hottest Day: 12 , Temperature: 48 

Month: 6 , Hottest Day: 12 , Temperature: 42 

Month: 7 , Hottest Day: 31 , Temperature: 41 

Month: 8 , Hottest Day: 30 , Temperature: 42 

Month: 9 , Hottest Day: 30 , Temperature: 51 

Month: 10 , Hottest Day: 31 , Temperature: 50 

Month: 11 , Hottest Day: 30 , Temperature: 49 

Month: 12 , Hottest Day: 10 , Temperature: 49 

```

## Coldest day per month (cell 51) — as originally computed

```
Month: 1 , Coldest Day: 11 , Temperature: 29 

Month: 2 , Coldest Day: 8 , Temperature: 30 

Month: 3 , Coldest Day: 9 , Temperature: 21 

Month: 4 , Coldest Day: 9 , Temperature: 23 

Month: 5 , Coldest Day: 9 , Temperature: 24 

Month: 6 , Coldest Day: 9 , Temperature: 24 

Month: 7 , Coldest Day: 9 , Temperature: 25 

Month: 8 , Coldest Day: 12 , Temperature: 29 

Month: 9 , Coldest Day: 9 , Temperature: 24 

Month: 10 , Coldest Day: 8 , Temperature: 22 

Month: 11 , Coldest Day: 8 , Temperature: 25 

Month: 12 , Coldest Day: 9 , Temperature: 26 

```

## Heat-zone counts and percentages (cells 54–55)

```
Yellow    43542
Green     41657
Orange    12407
Name: Heat_Index, dtype: int64
Yellow    44.609963
Green     42.678729
Orange    12.711309
Name: Heat_Index, dtype: float64```

## Findings as originally stated (cells 46, 56)

- **Q:** Which months were the hottest and coldest?
  **A:** Hottest months were February, May & October. June was the coldest month.
- **Q:** Which zone has the most recordings and how much?
  **A:** Yellow, 43542, 44.6%

The heat-zone answer survives the correction (zones don't depend on dates).
The hottest/coldest-months answer does not: with dates parsed correctly the
data covers only 28 July – 8 December 2018, so there is no February, May or
June data at all. Corrected results are in the notebook and README.md.
