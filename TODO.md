# To do: cover more new grad, college-level jobs

Ordered by how many good jobs each step should add for the effort. "You" marks steps that need your own account or decision.

## 1. Biggest gaps

- [ ] **Government jobs (USAJOBS).** Free official API with "recent graduates" listings. Mostly helps Washington DC. You: request a key at developer.usajobs.gov, then store it as a GitHub secret.
- [ ] **A broad job search API (Adzuna or similar).** Covers small and mid-size employers in every city, which the current lists miss. You: sign up for a free key at developer.adzuna.com and check its usage terms.
- [ ] **More career-site systems.** Add SmartRecruiters and Workable, which publish open job feeds like the Greenhouse, Lever and Ashby ones already used.
- [ ] **Nursing, teaching and lab jobs.** These mostly sit on hospital, school district and university sites. Pick the fields that matter first. You: choose.

## 2. Thin cities

Charlotte, Orlando, Tampa and Raleigh have the fewest jobs. Find which career system each employer uses, then add it to `companies.json`, or as a `link` if it blocks automatic checks.

- [ ] **Charlotte:** Bank of America, Truist, Wells Fargo, Duke Energy, Lowe's, Honeywell, Atrium Health
- [ ] **Raleigh-Durham:** Red Hat, Cisco, IBM, SAS, Epic Games, Biogen, IQVIA, Fidelity
- [ ] **Orlando:** Lockheed Martin, Siemens Energy, Disney, Universal, L3Harris, AdventHealth
- [ ] **Tampa:** Raymond James, Jabil, Citi, USAA, TECO Energy, BayCare
- [ ] **Atlanta:** Delta, Home Depot, Coca-Cola, UPS, Southern Company, Cox, NCR
- [ ] **Orange County:** Edwards Lifesciences, Boeing, Anduril (already read), Blizzard, Masimo, Disneyland
- [ ] **Links for every city.** Give each city the "search employers directly" list that Houston has.

## Industries: clean energy, semiconductors, infrastructure

- [ ] **Search links for the big employers** whose sites block automatic checks: NextEra, GE Vernova, Siemens Energy, Duke Energy; Intel, Micron, TSMC Arizona, Texas Instruments, Samsung Austin, Applied Materials, Lam Research; AECOM, HDR, Kimley-Horn, Kiewit, Burns & McDonnell.
- [ ] **State transportation departments.** Many run trainee engineer programs: Caltrans, TxDOT, NCDOT, GDOT, FDOT, NYSDOT, Illinois DOT.
- [ ] **Skilled programs with a degree track:** national labs (NREL, Argonne, Oak Ridge, Sandia) and utility rotation programs.
- [ ] **You:** if you plan to be a civil, structural or power engineer, check when you can take the FE exam. Many of these jobs ask for it.

## 3. Better matches

- [x] **Work authorization and clearance.** Shown where a source or the title says so. Only one source gives visa details, so most jobs have no note.
- [ ] **Graduation date.** Read "2027 graduates" or "Summer 2027 start" from titles and add a filter.
- [ ] **Salary.** Show it where the source gives one; several states require it in postings.
- [ ] **Closed jobs.** Test links on a schedule and drop dead ones sooner.
- [ ] **Weekly quality check.** Read 30 random jobs, and fix the word lists in `scraper.py` for any that are not entry level.

## 4. Easier to use

- [x] **Choose several cities at once.**
- [x] **New since your last visit.** Mark jobs you have not seen.
- [ ] **Daily email or phone alert** for chosen cities and fields. You: choose where it goes.
- [ ] **Move your marks between devices** with an export and import button.

## 5. Things only you can do

- [ ] **Handshake.** The best source of campus jobs, but it needs a student or alumni login, so set up saved searches and alerts there.
- [ ] **LinkedIn and Indeed alerts** for "new grad" and "entry level" in each city. Neither can be read by this site.
- [ ] **Workday alerts.** On sites such as Chevron, Shell and KBR, create a candidate account and turn on job alerts.
- [ ] **Career fairs.** Put your school's spring fair dates in your calendar.

## Yearly

- [ ] When new lists appear, update the years in the feed addresses at the top of `scraper.py`.
