import unittest

import scraper as s

NOW = 1_800_000_000


def raw(title="Software Engineer I", company="Acme", posted=NOW - s.DAY, place="Austin, TX"):
    return s.raw_job(company, title, [place], "https://x.test/1?utm_source=z&id=7", posted)


class Filters(unittest.TestCase):
    def test_field(self):
        for title, want in {
            "Software Engineer - Additive Manufacturing": "software", "Junior Full Stack Developer": "software",
            "Associate Manufacturing Engineer": "manufacturing", "Process Engineer I": "manufacturing",
            "Mechanical Design Engineer I": "manufacturing", "New Grad- Quality Engineer": "manufacturing",
            "Manufacturing/Industrial Engineer I": "manufacturing", "CNC Machinist": "manufacturing",
            "Product Manager Graduate": None, "Article Control Specialist": None, "Controls Engineer I": "manufacturing",
            "Digital Design Engineer - Digital Design Front-End": None, "AI & Automation Engineer": "software",
            "Claims Data Integrity and Quality Specialist": None, "Trading Production Engineer": None, "Server Repair Technician 1": None,
        }.items():
            self.assertEqual(s.field_of(title), want, title)

    def test_level(self):
        for title, want in {
            "Software Engineer New Grad": "stated", "Quality Engineer I": "stated", "Engineer 1, Mechanical": "stated",
            "Mechanical Engineer I - IV": "stated", "Machine Learning Engineer Graduate - Lead Ads": "stated",
            "Software Engineer / Member of Technical Staff": "listed", "Software Engineer": "listed",
            "Senior Software Engineer": None, "Process Engineer 4": None, "Software Engineer II": None,
            "Software Engineering Intern": None, "Part-Time Student - Manufacturing Engineering": None, "Quality Engineering Mgr - L5": None,
        }.items():
            self.assertEqual(s.level_of(title, True), want, title)
        self.assertIsNone(s.level_of("Software Engineer", False))

    def test_metros(self):
        for place, want in {"NYC": "New York", "New York, New York, United States": "New York", "New York": "New York",
                            "New York-Office(27th St)": "New York", "Rome, NY": None, "Rochester, New York, United States": None,
                            "New York, United States": "New York", "Brooklyn Park, MN": None, "Manhattan Beach, CA": "Los Angeles", "Washington, District Of Columbia": "Washington DC",
                            "Arlington, VA": "Washington DC", "DC-Washington": "Washington DC", "Arlington, TX": None, "Seattle, Washington": None, "Washington": None,
                            "SF": "San Francisco", "San Jose, CA": "San Francisco", "LA": "Los Angeles", "Ruston, LA": None,
                            "Pasadena, CA": "Los Angeles", "Pasadena, TX": "Houston", "Chicago, IL": "Chicago",
                            "Costa Mesa, California, United": "Orange County", "Lake Forest, CA": "Orange County",
                            "Lake Forest, IL": "Chicago", "GA Atlanta": "Atlanta", "Durham, NC": "Raleigh", "Durham, NH": None,
                            "North Carolina - Charlotte": "Charlotte", "Charlottesville, VA": None, "Port Charlotte, FL": None,
                            "FL - Orlando": "Orlando", "St. Petersburg/Tampa, FL": "Tampa", "Saint Petersburg, Florida": "Tampa"}.items():
            self.assertEqual(s.metros_of([place]), [want] if want else [], place)
        self.assertEqual(s.country_of("LA"), "US")

    def test_industries(self):
        E, S, T = s.INDUSTRIES
        for (company, title), want in {
            ("First Solar", "Process Engineer I"): [E], ("X", "Energy Storage-Quality Engineer I"): [E],
            ("X", "Graduate Electrical Power Engineer"): [E], ("X", "Power Management IC Designer"): [S],
            ("Micron Technology", "Accountant I"): [S], ("X", "ASIC Design Engineer New Grad"): [S],
            ("HNTB", "Engineer I"): [T], ("X", "Entry-Level Civil Engineer"): [T], ("X", "Bridge Engineer - Entry Level"): [T],
            ("X", "Software Engineer (Data Infrastructure)"): [], ("X", "Software Engineer I"): [], ("Intelsat", "Engineer I"): [],
        }.items():
            self.assertEqual(s.industries_of(company, title), want, title)

    def test_industry_jobs_kept_across_the_us_only(self):
        kept = lambda place: len(s.build([("J", "", "strict", [raw("Entry-Level Civil Engineer", place=place)])], {}, NOW)["jobs"])
        self.assertEqual([kept("Boise, ID"), kept("Leeds, UK")], [1, 0])

    def test_country(self):
        for place, want in {"Austin, TX": "US", "Remote in USA": "US", "Toronto, ON": "Canada", "London, UK": "UK",
                            "Newton, New Jersey": "US", "Berlin, Germany": "Other"}.items():
            self.assertEqual(s.country_of(place), want, place)


class Parsers(unittest.TestCase):
    def test_zapply(self):
        row = ('| **Graco** | Manufacturing Engineer I | Dayton, MN,... | First seen 2d |  | '
               '[<img src="a.png" alt="Apply">](https://g.test/j/1?utm_source=zapply) |\n')
        self.assertEqual(s.parse_zapply(row, NOW), [
            {"company": "Graco", "title": "Manufacturing Engineer I", "locations": ["Dayton, MN"],
             "url": "https://g.test/j/1", "posted": NOW - 2 * s.DAY}])

    def test_jobright(self):
        text = ("| **[Acme](http://a.test)** | **[Tax Associate I](https://jobright.ai/jobs/info/1?utm_source=1)** | Tampa, FL, United States | On Site | Jan 14 |\n"
                "| ↳ | **[Auditor I](https://jobright.ai/jobs/info/2)** | Tampa, FL, United States | Hybrid | Dec 28 |\n")
        a, b = s.parse_jobright(text, NOW)  # NOW is 2027-01-15
        self.assertEqual((a["company"], a["url"], a["posted"]), ("Acme", "https://jobright.ai/jobs/info/1", 1799884800))
        self.assertEqual((b["company"], b["posted"]), ("Acme", 1798416000))
        kept = lambda title: len(s.build([("J", "", "strict", [s.raw_job("A", title, ["Tampa, FL"], "https://x.test", NOW)])], {}, NOW)["jobs"])
        self.assertEqual([kept("Tax Associate"), kept("Staff Accountant I"), kept("Accountant"), kept("Retail Associate")], [1, 0, 0, 0])

    def test_career_boards(self):
        g = s.parse_greenhouse('{"jobs":[{"title":"A","absolute_url":"https://a.test","location":{"name":"X; Y"},'
                               '"updated_at":"2026-12-01T00:00:00-05:00"}]}', "C")[0]
        self.assertEqual((g["locations"], g["posted"]), (["X", "Y"], 1796101200))
        l = s.parse_lever('[{"text":"A","hostedUrl":"https://a.test","createdAt":5000,"categories":{"location":"X"}}]', "C")[0]
        self.assertEqual((l["locations"], l["posted"]), (["X"], 5))
        a = s.parse_ashby('{"jobs":[{"title":"A","jobUrl":"https://a.test","location":"X",'
                          '"publishedAt":"2026-12-01T05:00:00.000+00:00"}]}', "C")[0]
        self.assertEqual((a["locations"], a["posted"]), (["X"], 1796101200))

    def test_unsafe_url_is_dropped(self):
        self.assertEqual(s.clean_url("javascript:alert(1)"), "")


class Houston(unittest.TestCase):
    def parse(self, title, place="Houston, Texas", posted="Posted 3 Days Ago", path="/job/Houston-Texas/x_1"):
        page = {"jobPostings": [{"title": title, "externalPath": path, "locationsText": place, "postedOn": posted}]}
        return s.parse_workday(page, "https://a.wd1.myworkdayjobs.com/S", "A", NOW)

    def titles(self, jobs):
        return [j["title"] for j in s.build([("A", "", False, (jobs, 9))], {}, NOW)["jobs"]]

    def test_workday(self):
        j = self.parse("Geologist I")[0]
        self.assertEqual((j["url"], j["posted"]),
                         ("https://a.wd1.myworkdayjobs.com/S/job/Houston-Texas/x_1", NOW - 3 * s.DAY))
        self.assertTrue(self.parse("Geologist I", posted="Posted 30+ Days Ago")[0]["over30"])
        self.assertEqual(len(self.parse("Geologist I", place="13 Locations")), 1)
        self.assertEqual(self.parse("Geologist I", place="13 Locations", path="/job/Midland-Texas/x_1"), [])
        self.assertEqual(self.parse("Geologist I", place="Midland, Texas"), [])

    def test_any_degree_job_in_houston(self):
        for title, kept in {"Landman I": True, "2026-2027 Petroleum Engineer - Full Time": True,
                            "Finance Development Program": True, "Associate Accountant": True, "Lab Technician I": False,
                            "Senior Geologist": False, "Geologist": False, "2026-2027 Land Intern": False}.items():
            self.assertEqual(self.titles(self.parse(title)), [title] if kept else [], title)

    def test_degree_note(self):
        d = s.build([("A", "", False, (self.parse("Geologist I"), 9))], {}, NOW)
        self.assertEqual(d["jobs"][0]["degree"], "likely")

    def test_employer_links(self):
        self.assertEqual(s.employer_links([{"name": "K", "board": "workday", "id": "k.wd5/S"},
                                           {"name": "E", "board": "link", "id": "https://e.test/"}, {"name": "G", "board": "lever", "id": "g"}]),
                         [{"name": "E", "url": "https://e.test/", "city": "Houston"}, {"name": "K", "url": "https://k.wd5.myworkdayjobs.com/S?q=Houston", "city": "Houston"}])

    def test_no_matches_is_not_a_failure(self):
        self.assertTrue(s.build([("A", "", False, ([], 9))], {}, NOW)["sources"][0]["ok"])


class Build(unittest.TestCase):
    def test_merges_duplicates_and_drops_old(self):
        d = s.build([("A", "", True, [raw(), raw(place="Reno, NV"), raw("Process Engineer I", posted=NOW - 90 * s.DAY)]),
                     ("B", "", True, [raw(company="Acme, Inc.")])], {}, NOW)
        self.assertEqual(len(d["jobs"]), 1)
        self.assertEqual(d["jobs"][0]["locations"], ["Austin, TX", "Reno, NV"])
        self.assertEqual(d["jobs"][0]["url"], "https://x.test/1?id=7")

    def test_age_limits(self):
        old = lambda d, **k: raw(posted=NOW - d * s.DAY, **k)
        kept = lambda job, curated: len(s.build([("A", "", curated, [job])], {}, NOW)["jobs"])
        self.assertEqual([kept(old(60), True), kept(old(60, place="Chicago, IL"), True), kept(old(150), False),
                          kept(old(200), False)], [0, 1, 1, 0])

    def test_failed_source_keeps_yesterday(self):
        old = s.build([("A", "", True, [raw()])], {}, NOW)
        new = s.build([("A", "", True, OSError("down"))], old, NOW + s.DAY)
        self.assertEqual(len(new["jobs"]), 1)
        self.assertFalse(new["sources"][0]["ok"])

    def test_closed_job_disappears(self):
        old = s.build([("A", "", True, [raw()])], {}, NOW)
        new = s.build([("A", "", True, [raw("Quality Engineer I")])], old, NOW + s.DAY)
        self.assertEqual([j["title"] for j in new["jobs"]], ["Quality Engineer I"])

    def test_same_posting_worded_differently(self):
        a, b = raw("Runtime Software Engineer I", place="Austin, Texas, United States"), raw("Runtime Software Engineer New Grad (PhD)")
        other = {**raw("Process Engineer I"), "url": a["url"]}
        d = s.build([("A", "", True, [a, other]), ("B", "", True, [b])], {}, NOW)
        # Two jobs from one source can share an address, such as a general careers page, so both stay.
        self.assertEqual([j["title"] for j in d["jobs"]], ["Process Engineer I", "Runtime Software Engineer I"])
        job = d["jobs"][1]
        self.assertEqual((job["aka"], job["advanced"], job["locations"]),
                         (["acme|runtimesoftwareengineernewgradphd"], "PhD", ["Austin, TX"]))

    def test_added_is_when_the_site_first_listed_it(self):
        build = lambda jobs, previous, now: {j["title"]: j["added"] for j in s.build([("A", "", True, jobs)], previous, now)["jobs"]}
        first = s.build([("A", "", True, [raw()])], {}, NOW)
        self.assertEqual(build([raw(), raw("Quality Engineer I")], first, NOW + s.DAY),
                         {"Software Engineer I": NOW, "Quality Engineer I": NOW + s.DAY})
        del first["jobs"][0]["added"]  # written by an earlier version
        self.assertEqual(build([raw()], first, NOW + s.DAY), {"Software Engineer I": NOW - s.DAY})


class Requirements(unittest.TestCase):
    def test_advanced_degree(self):
        for title, want in {"Data Scientist (PhD)": "PhD", "Software Engineer (Master's)": "Master's", "Engineer - MS/PhD": "Master's",
                            "Engineer - Master's/PhD": "Master's", "Engineer New Grad - BS/MS Degree": "", "Engineer I": "",
                            "Combat Systems Engineer I": "", "MBA Rotational Program": "Master's"}.items():
            self.assertEqual(s.advanced_of(title), want, title)
        self.assertEqual(s.advanced_of("Research Scientist", ["PhD"]), "PhD")
        self.assertEqual(s.advanced_of("Research Scientist", ["Master's", "PhD"]), "Master's")
        self.assertEqual(s.advanced_of("Data Scientist (PhD)", ["Bachelor's", "PhD"]), "")

    def test_work_authorization(self):
        listing = ('[{"active":true,"company_name":"A","title":"%s","locations":["Austin, TX"],"url":"https://x.test/1",'
                   '"date_posted":1799990000,"sponsorship":"%s"}]')
        visa = lambda title, said: s.build([("A", "", True, s.parse_listings(listing % (title, said)))], {}, NOW)["jobs"][0]["visa"]
        self.assertEqual(visa("Software Engineer I", "U.S. Citizenship is Required"), "citizens")
        self.assertEqual(visa("Software Engineer I", "Other"), "")
        self.assertEqual(visa("Junior Software Developer - TS/SCI", "Other"), "clearance")

    def test_tidy_places(self):
        self.assertEqual(s.tidy_places(["NYC", "New York, New York, United States", "Austin, Texas", "Remote, United States",
                                        "Toronto, ON, Canada", "London, UK"]),
                         ["New York, NY", "Austin, TX", "Remote, United States", "Toronto, ON, Canada", "London, UK"])


class PayAndDates(unittest.TestCase):
    def test_graduation_date(self):
        for (title, text), want in {
            ("New Grad 2027 - Engineer I", ""): [202612, 202712, "2027 graduates"],
            ("Civil Engineer (May 2027 Graduate)", ""): [202705, 202705, "May 2027 graduates"],
            ("Auditor I - Summer 2027", ""): [202606, 202708, "Starts Summer 2027"],
            ("Software Engineer Graduate - 2027 Start", ""): [202609, 202712, "Starts 2027"],
            ("Engineer 1 - 20065069", ""): None, ("Engineer I", "Founded in 2026. We grew in 2027."): None,
            ("Engineer I", "A student graduating between Fall 2026 and Summer 2027. Apply now."): [202608, 202708, "Graduating Fall 2026 to Summer 2027"],
            ("Trader I", "Must be graduating August 2027 or prior"): [202508, 202708, "Graduating by Aug 2027"],
            ("Consultant I", "Start Date: July 2027. If you have already graduated, apply to the April 2027 role."): [202607, 202707, "Starts Jul 2027"],
        }.items():
            self.assertEqual(s.grad_of(title, text), want, title + text)

    def test_pay(self):
        for text, want in {"Base salary range: $85,000 - $110,500 per year": "$85K–$110K a year", "Pay is $28.50 to $35/hour": "$28.50–$35 an hour",
                           "The salary is $120k–$150k": "$120K–$150K a year", "salary: $120-150K": "", "We raised $50,000 - $90,000 for charity": "",
                           "Pay: a sign-on bonus of $5,000 - $10,000": ""}.items():
            self.assertEqual(s.pay_in(text), want, text)
        self.assertEqual(s.greenhouse_details({"content": "&lt;p&gt;Hi&lt;/p&gt;", "pay_input_ranges": [
            {"min_cents": 9000000, "max_cents": 10000000, "currency_type": "USD"},
            {"min_cents": 8000000, "max_cents": 9500000, "currency_type": "USD"}]}), ("Hi", "$80K–$100K a year"))


class ClosedPostings(unittest.TestCase):
    def checked(self, answers, urls):
        """Run the checker on web pages that answer with the given (status, redirect, page)."""
        real, s.look = s.look, lambda url: answers[url]
        try:
            # one id, so that every page is due on the same day
            return s.Checker().run([{"id": "", "url": u, "title": "Engineer I", "source": "A"} for u in urls], 0)
        finally:
            s.look = real

    def test_only_a_clear_answer_closes_a_job(self):
        found = self.checked({
            "https://a.test/1": (302, "https://b.test/1", ""), "https://b.test/1": (404, "", ""),
            "https://c.test/1": (200, "", "<p>This job has expired</p>"), "https://d.test/1": (200, "", "<script>'This job has expired'</script>Apply"),
            "https://e.test/1": (403, "", ""), "https://f.test/1": (500, "", ""),
        }, [f"https://{x}.test/1" for x in "acdef"])
        self.assertEqual(sorted(u.split("/")[2][0] for u, r in found.items() if r[0]), ["a", "c"])

    def test_site_that_calls_everything_closed_is_not_believed(self):
        urls = [f"https://a.test/{i}" for i in range(5)]
        self.assertEqual(self.checked({u: (404, "", "") for u in urls}, urls), {})

    def test_another_source_replaces_a_closed_address(self):
        a, b = raw(), {**raw(), "url": "https://y.test/2"}
        d = s.build([("A", "", True, [a]), ("B", "", True, [b])], {}, NOW, {a["url"]: NOW})
        self.assertEqual([j["url"] for j in d["jobs"]], ["https://y.test/2"])

    def test_details_survive_a_day_without_an_answer(self):
        d = s.build([("A", "", True, [raw()])], {}, NOW)
        url = d["jobs"][0]["url"]
        s.add_details(d, {url: (False, "$80K a year", [202701, 202706, "x"])}, {})
        again = s.build([("A", "", True, [raw()])], d, NOW + s.DAY)
        s.add_details(again, {}, d)
        self.assertEqual((again["jobs"][0]["pay"], again["jobs"][0]["grad"][2]), ("$80K a year", "x"))


if __name__ == "__main__":
    unittest.main()
