## Improvement log (2026-12-29)

- Route 3 (key data private, method described): level 4, mark "our code, never run on the author's data". Built by Opus 5.5.
- Gate: SES microdata of the 18 European countries need an application to Eurostat; the exposure scores of the companion study (Georgieff and Hyee 2021, census study 1835) are not published (its journal supplement holds none). Only inputs of stated steps are missing, so the build went on.
- Search on 29 December: two GitHub searches and the DataCite index; nothing of the author.
- Built: Python chain from SES and CPS records to Table 4.3 column 1 (hourly wages, lower bound of note 7, weighted P10/P50/P90 by country, occupation and year, 2014-18 log change, OLS with country fixed effects and HC1 errors, one-s.d. conversion). Exposure by country and occupation is an input (output of the census code for 1835 or 5377).
- Made-up files (19 countries, 43 groups, 20 absent cells, bound cells under both rules) plant slopes -0.20, -0.12, -0.08; chain gives -0.200002, -0.120004, -0.079998 with 664 cells.
- Separate implementation agrees: cells to 5e-16, coefficients and robust s.e. to 1e-9. 27 of 27 tests pass; 8 of 8 planted errors caught; clean copy identical.
- Printed arithmetic: 0.176 (implied) x 0.0850 = 1.496, rounds to the printed 1.5.
- Open choices as switches (out/choices.tsv): percentile definition, weights, bottom-coding at the bound, median population, CPS sample and hours, crosswalk split, the 36 groups, exposure scaling. SES and CPS column names unverified.
- Not done: exposure itself, controls of column 2, Tables 4.1, 4.2, 4.4, 4.5, A A.1.

## Second check (2026-12-29)
- Own version (from the paper, the frozen note and the made-up files, before the code; clock in 1922-check/mine.txt): same 664 cells, y per cell within 5e-16, coefficient -0.200004, s.d. 0.255914. Clean copy identical; 27/27, 8/8.
- Real error, fixed: Eurostat's SES format has B43 = hourly earnings and B42 = earnings of the reference month; the build divided B43 by hours. settings ses.earnings_month now B42; made-up SES files now carry A11 (NUTS-1), B42, B43. No number moved; the old reading now fails 13 of 27 tests. Report line on column names corrected.
- Planted by the checker: self-employed kept in CPS (13 tests fail), minimum wage merged on country only (9), SES weight from the age column (13), crosswalk weight not split (only hand case T6 fails: the made-up crosswalk never crosses ISCO groups).
- Paper's word: hourly gross wages from SES and CPS, the note 7 bound, P90/P10 log change, country effects, robust errors, IT groups out, 36 groups. Our reading, all in choices.tsv: column names and wage formula, bottom-coding, median population, DE 2014 without a minimum (fact: statutory minimum from 2015), weights and Stata percentiles, 63 and 95 out (supported by the 36 names of Figure 2.1), 0-1 scaling (Figure 2.1 axis runs 0 to 1), s.d. 0.176 implied.
- T7 (0.176 x 0.085 rounds to 1.5) cannot fail: 0.176 is derived from 1.5. Wiki line above gives -0.200002 and -0.079998; the run gives -0.200004 and -0.080000.
- Level 4 holds (precedents 1892, 3485): every step that makes the number is stated; missing are inputs (SES microdata on application, exposure scores of the companion study).
