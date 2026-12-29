# Improvement report: code for the main regression of the study of AI and wage inequality within occupations

| | |
|---|---|
| Study | Artificial Intelligence and Wage Inequality |
| Authors | Alexandre Georgieff, 2024 |
| Version used | OECD Artificial Intelligence Papers No. 13, April 2024, https://doi.org/10.1787/bf98a45c-en |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: the code now exists; it cannot run, because the wage records of 18 of the 19 countries need an application to Eurostat and the exposure scores of the companion study are not published; mark "our code, never run on the author's data" |
| Date | 29 December 2026 |
| Done by | Opus 5.5 (search, code and tests), under the census project's improvement protocol |
| Cost | 5.01 dollars at API list prices: 2.89 for the searches, the code and its checks and 2.12 for the second check and this repository |

## 1. Summary
The paper describes its method in detail, and no code or data have been published. This improvement adds Python code, written from the paper, for its main result: Table 4.3, column 1, where the coefficient on exposure to AI is -0.0850 (robust standard error 0.0350, 664 country-occupation cells), so that in occupations one standard deviation more exposed the ratio of the 90th to the 10th wage percentile grew 1.5 percentage points less from 2014 to 2018. The code goes from the wage records of employees to that coefficient, has been tested on made-up files, and has never run on the author's data.

## 2. What the author published
The paper only. At scoring (22 and 23 December 2026) these places were searched: the publisher's page (one file, the paper), Crossref, IDEAS, the programme page named in the acknowledgements, GitHub, Zenodo, Hugging Face and the DataCite index (which covers openICPSR, Harvard Dataverse and Zenodo). Nothing was found. The supplementary file of the journal version of the companion study (Georgieff and Hyee, 2021, from which the paper takes its measure of exposure) was read on 23 December 2026: it holds more tables and figures of results, not the exposure scores. On 29 December 2026 two GitHub searches (title words, author name) and the DataCite index were searched again: nothing new.

## 3. What was improved
Two modules, a runner and a settings file, in `improved/code/`.
- `chain.py` holds each step of the paper. Hourly wages of employees from the EU Structure of Earnings Survey (SES) records and from the outgoing rotation groups of the US Current Population Survey (CPS), with US occupations carried to two-digit ISCO-08 through two crosswalks. The lower bound of note 7 (four fifths of the hourly minimum wage, or one quarter of the median wage where there is no national minimum). Weighted 10th, 50th and 90th percentiles by country, occupation and year. The 2014 to 2018 log change of P90/P10 (and of P90/P50 and P50/P10, Table 4.3 columns 3 and 5). The sample of 19 countries and 36 occupations, with every absent cell listed with its reason. Equation 2 without controls: least squares with country fixed effects and robust standard errors. The standard deviation of exposure and the conversion of pages 30 and 31.
- Exposure to AI by country and occupation is an input. The paper takes it from Georgieff and Hyee (2021). The census project wrote code for that step in its improvements of that study and of a later study that uses the same measure; their output is the input here.
- `run_all.py` runs the chain from one folder of inputs and stops with a clear message when an input is missing.
- `settings.json` holds every open choice of section 6 as a named switch.

## 4. How it was checked
All checks ran on made-up files shaped like the real ones: SES files by country and wave with blanks, CPS monthly files with records outside the earnings sample, self-employed workers and hours that vary, many-to-many crosswalks, all 43 ISCO-08 sub-major groups, 20 of the 684 cells absent (10 with no 2018 records, 10 with no exposure value), and cells where the lower bound decides the 10th percentile, under the minimum wage rule and under the median rule (Germany in 2014).
- The made-up files plant slopes of -0.20 for P90/P10, -0.12 for P90/P50 and -0.08 for P50/P10. The chain gives back -0.200002, -0.120004 and -0.079998 (the small gaps come from rounding US wages to cents), with 664 cells, 19 countries and 36 occupations.
- A separate implementation (plain loops over records, its own weighted percentile, statsmodels for the regression) gives the same 664 cells, the same changes in each cell (largest gap 5e-16), the same coefficients and robust standard errors (gaps below 1e-9) and the same standard deviation of exposure.
- The lower bound for Germany in 2014 equals one quarter of the median of the design; the bound equals four fifths of the minimum wage for every other country and year.
- Hand cases: the weighted percentile at a tie and with weights, the CPS crosswalk split of a weight over three groups, a weekly wage divided by hours with a self-employed worker left out. All pass.
- The arithmetic of pages 30 and 31 on printed values: 0.176 (implied, not printed) times 0.0850 is 1.496 percentage points, which rounds to the printed 1.5.
- Eight planted errors were each caught by at least three tests: no lower bound, Germany given a minimum wage in 2014, unweighted percentiles, IT occupations kept, classical standard errors, P90/P50 in place of P90/P10, exposure merged on occupation only, weekly earnings not divided by hours.
- A clean copy of the code and tests in a new folder gave identical outputs and identical made-up files. 27 of 27 tests pass.
- Not checked: no number of the paper could be compared, because the code has never run on the author's inputs.

## 5. What it does not do
It does not give any number of the paper. The made-up files give no evidence about AI and wages. It does not build the exposure to AI, which comes from the companion study and needs that study's unpublished link of abilities to survey tasks. It does not cover the controls of Table 4.3 column 2, the wage growth results between occupations (Tables 4.1 and 4.2), the results by group (Tables 4.4 and 4.5) or the robustness table of the annex.

## 6. Choices the paper does not state
Each is a switch in `settings.json`; the full list with the place in the paper is in `improved/out/choices.tsv`.
- Hourly wage in SES: earnings of the reference month divided by paid hours of that month, Eurostat's definition.
- CPS: outgoing rotation groups, wage and salary workers; hourly earnings for those paid by the hour, else weekly earnings divided by usual weekly hours; "hours vary" dropped; all twelve months of each year.
- Survey weights in the percentiles: used. Percentiles: Stata's weighted definition.
- The lower bound of note 7: wages below it are set to it (not dropped). The median of the one quarter rule is the weighted median of all employees of the country and year.
- No minimum cell size beyond one record in each year. The paper does not say which 20 cells are absent.
- The 36 occupations: all two-digit ISCO-08 groups except the armed forces, the two IT groups the paper excludes (note 5), subsistence farmers and street vendors. The last two are our inference, from their absence among the 36 names of Figures 2.1 and 2.5.
- Exposure scaled to 0 and 1 over the cells of the regression, as in the census code for the companion study; the standard deviation over the same cells. The paper does not print the standard deviation; 0.015 divided by 0.0850 gives 0.176.
- Column names of the SES records were checked by the second check against Eurostat's published SES 2018 transmission format: occupation B23, hours paid in the reference month B32, gross earnings in the reference month B42, grossing-up factor B52 (B43 is Eurostat's own hourly figure, earnings over paid hours; the first build had read B43 as monthly earnings, which the second check corrected). The CPS column names come from public documentation as known to us and have not been checked against the files. All are settings, to be confirmed by whoever holds the files.

## 7. How to get the data
- SES microdata, 2014 and 2018, for Belgium, Czechia, Denmark, Estonia, Finland, France, Germany, Greece, Hungary, Italy, Lithuania, the Netherlands, Norway, Poland, Slovenia, the Slovak Republic, Spain and Sweden: from Eurostat, on application by a recognised research body.
- CPS basic monthly files, 2014 and 2018: public, from the Census Bureau. Crosswalks: Census Bureau (Census 2010 occupation codes to SOC 2010) and Bureau of Labor Statistics (SOC 2010 to ISCO-08).
- Hourly minimum wage by country and year, in the currency of the wage records (Lithuania changed to the euro in 2015): Eurostat and OECD minimum wage data; US federal minimum 7.25 dollars.
- Exposure to AI by country and occupation: from the census project's code for the companion study, which needs PIAAC files (public for most countries) and the companion authors' list of tasks and link of abilities to tasks (not published; from those authors or the OECD).
The repository holds no data.

## 8. How to run it
Python 3.11 with pandas 2.2, numpy 1.26 and statsmodels 0.14 (statsmodels for the tests only).
- Made-up files: `python3 test/make_fake.py <folder>`
- Tests: `python3 test/test_all.py <folder> out` and `python3 test/planted.py <folder> out`
- With real inputs laid out as in the head of `code/run_all.py`: `python3 code/run_all.py <inputs folder> out`

## 9. Files
- `original/`: none (the author published no materials).
- `improved/code/`: `chain.py`, `run_all.py`, `settings.json`.
- `improved/test/`: `make_fake.py` (made-up files), `independent.py` (the separate implementation), `test_all.py`, `planted.py`.
- `improved/out/`: `checks.txt`, `planted.txt`, `choices.tsv`.
