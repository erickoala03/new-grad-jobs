# New grad job board

A website listing entry-level software and manufacturing jobs, plus entry-level degree jobs of any kind in twelve US metro areas, suburbs included: Houston, New York, Washington DC, the San Francisco Bay Area, Los Angeles, Orange County, Chicago, Atlanta, Raleigh, Charlotte, Orlando and Tampa. It also follows three industries across the US: clean energy and EVs, semiconductors, and transportation and infrastructure. GitHub checks for new ones twice a day, for free.

## Put it online

1. Create a **public** GitHub repository and push this folder to its `main` branch.
2. In the repository, open **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Open **Actions → Daily job check → Run workflow**.

The site appears at `https://<your-username>.github.io/<repository>/`. It then updates twice a day, at about 10:17 and 22:17 UTC; change the `cron` lines in `.github/workflows/daily.yml` for another time. If the first push ran before step 2, that run fails; step 3 fixes it.

## Run it on your computer

Needs Python 3.11 or newer and nothing else.

    python3 scraper.py                        # collect today's jobs
    python3 -m http.server 8000 -d site       # then open http://localhost:8000
    python3 test_scraper.py                   # run the tests

## Where jobs come from

- Career boards of the employers in `companies.json` (Greenhouse, Lever and Ashby public APIs; Workday sites for Houston employers)
- [Simplify](https://github.com/SimplifyJobs/New-Grad-Positions)
- [Zapply](https://github.com/zapplyjobs/New-Grad-Jobs-2027), whose terms require the credit link in the site footer and forbid resubmitting listings to job aggregators
- [vanshb03](https://github.com/vanshb03/New-Grad-2027)
- [Jobright](https://github.com/jobright-ai/2026-Engineering-New-Grad) lists for 13 fields, keeping only titles that state entry level

LinkedIn, Indeed and Handshake are not included: they do not offer open access to their listings.

The feed addresses contain "2027". When next year's lists appear, update the addresses at the top of `scraper.py`.

## Change what it shows

- **Add an employer:** find its careers page address. `boards.greenhouse.io/spacex` means board `greenhouse`, id `spacex`; `jobs.lever.co/...` and `jobs.ashbyhq.com/...` work the same way. Add a line to `companies.json`.
- **Add a Houston employer that uses Workday:** `https://kbr.wd5.myworkdayjobs.com/KBR_Careers` means board `workday`, id `kbr.wd5/KBR_Careers`. Only its Houston-area jobs are read, when Workday allows it.
- **Add a search link for an employer that cannot be read:** add a line with board `link`, the city's name as `city`, and the web address as `id`.
- **Change the job types:** edit the `SOFTWARE`, `MANUFACTURING`, `ENTRY` and `SENIOR` word lists in `scraper.py`.
- **Keep jobs longer:** change `MAX_AGE_DAYS` (45), `CITY_MAX_AGE_DAYS` (120, for the listed cities), `PROGRAM_MAX_AGE_DAYS` (180, for new grad programs there that Simplify still marks open) or `BOARD_MAX_AGE_DAYS` (180, for employers' own boards).
- **Add an industry or an employer to one:** edit `INDUSTRIES` in `scraper.py`.
- **Add a city:** add it to `METROS` in `scraper.py`. Its button appears by itself.

## Notes on each job

- **Asks for a PhD / a Master's or PhD:** a source lists only those degrees, or the title says so. The "No Master's or PhD" filter hides these. Edit `PHD` and `MASTERS` in `scraper.py` to change the title check.
- **US citizens only, No visa sponsorship, Offers visa sponsorship, Needs a security clearance:** shown only when a source or the title says so. A job without a note may still have the requirement.
- **Salary:** from the posting's own pay fields, or the first pay range in its text. Only Greenhouse, Lever and Ashby postings can be read, so most jobs show none.
- **Graduation or start date:** from the title, or from the text of the same postings. "Starts Summer 2027" counts as suiting anyone who graduates in the year before.
- **New:** first listed here since your last visit in this browser.

When two sources list the same posting under different titles, the site shows it once.

Saved and applied jobs stay in their lists after the posting closes, marked "No longer listed here". Marks are kept in your browser only, so clearing its data removes them.

## Closed jobs

Each run asks Greenhouse, Lever and Ashby whether their postings are still open. Other job pages are opened every third day, and a job is dropped when its page is missing or says it has closed. Workday pages are never opened, and a site that refuses is left alone for that run. If most pages on a site look closed, the answers are ignored, because the site is probably turning the checker away.

## City jobs

In the listed cities the site keeps entry-level jobs in any field, as long as they need a degree. Two notes tell you how that was decided:

- **Asks for a degree:** Simplify lists a degree for the posting.
- **Usually needs a degree:** judged from the title (engineer, geologist, analyst, accountant and so on). This covers jobs read from Workday sites, where a bot check guards the description pages, so the scraper reads only the search results. Edit `DEGREE_WORK` in `scraper.py` to change it.

Workday often refuses automatic requests. The scraper stops visiting Workday sites for the day at the first refusal and starts with a different employer each day, so oil and energy coverage is partial. Houston, Charlotte, Raleigh, Orlando and Tampa link to big employers' own job searches to fill the gap. Entries with board `link` in `companies.json` are only linked, never read.

If a source fails, its previous jobs stay on the site and the run log shows `FAIL` beside its name.
