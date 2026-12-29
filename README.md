# Improvement of "Artificial Intelligence and Wage Inequality" (Georgieff)

OECD Artificial Intelligence Papers No. 13, April 2024, https://doi.org/10.1787/bf98a45c-en

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that goes from worker wage records to the wage gaps by country and occupation group and to the regression of Table 4.3,
column 1, with tests on made-up files. Everything is in `improved/`. It holds none of the author's materials and no data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1787/bf98a45c-en. The author published no code and no data. Section 2 of the report lists the places searched.
- **Wage records of the 18 European countries**: the Structure of Earnings Survey, 2014 and 2018, released by Eurostat as microdata for
  scientific purposes, on application by a recognised research body.
- **Wage records of the United States**: the Current Population Survey basic monthly files, 2014 and 2018, public at the Census Bureau.
- **Exposure to AI by country and occupation group**: from the companion study of Georgieff and Hyee (2021); the scores are not published.
  `improved/inputs/SOURCES.tsv` names every input.

## Running

Python 3 with numpy, pandas and statsmodels. From `improved/`:

    python3 test/make_fake.py ../fake                    # made-up wage records of 19 countries
    python3 code/run_all.py ../fake ../out-made-up       # the chain on the made-up files
    python3 test/test_all.py ../fake ../out-tests        # the checks
    python3 test/planted.py ../fake ../out-planted       # planted errors, each must be caught

On real files: set their column names and paths in `code/settings.json`, then `python3 code/run_all.py <inputs folder> <output folder>`.
