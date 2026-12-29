# Illini Scheduler archive

Every class at the University of Illinois Urbana-Champaign since Summer 2026: what was offered, who taught it, and the
average GPA of each class and professor. [Illini Scheduler](https://illini-scheduler.github.io/illini-scheduler/) shows
only the current terms, so this repository keeps the older ones. It is unofficial and not affiliated with the University.

The files are CSV: click one to read it here, or download it and open it in Excel or Google Sheets. On the 1st of each
month a job updates the terms still running and adds GPAs once they're released. To see how a term looked in an earlier
month, open a file and press **History**.

## What's here

[terms.csv](terms.csv) lists every term, how many classes it has and when they were last read. Each term has a folder:
`2026-su` is Summer 2026, `2026-fa` Fall 2026, `2027-wi` Winter 2027 and `2027-sp` Spring 2027.

| File | One row for each | What it says |
| --- | --- | --- |
| `courses.csv` | Course | Title, credit hours, description, prerequisites and gen-eds |
| `sections.csv` | Meeting of a section | CRN, type, days, times, room, professors, and the notes and restrictions |
| `gpa-by-class.csv` | Course | Average GPA, students, and the percentage of A, B, C, D or F, and W |
| `gpa-by-professor.csv` | Professor in a course | The same |

`catalog/2026-2027/` has that catalog year's requirements for majors, minors and certificates, and the credit AP, IB, SAT
and ACT scores give, as Illini Scheduler reads them. Each file links its source. Check with your advisor before relying
on them.

## Good to know

- **No GPA files in a term's folder** means its grades aren't out yet.
- **A missing GPA** usually means a small class: the University withholds sections of 20 or fewer students.
- **GPAs** use A+ and A 4.0, A- 3.67, B+ 3.33 and so on. `students` counts letter grades and Ws.
- **Summer 2026** ended before this archive began, so its classes come from Wade's copy, which has no section notes.
- **Titles and descriptions** are the newest ones we have, which can be a later term's.
- **Days** are M T W R F S U: R is Thursday and U is Sunday.

## What's left out

Ratings from Rate My Professors, and anything a student wrote or saved on the site: reviews, plans and accounts.

## Where it comes from

- Classes: the University's [Course Explorer](https://courses.illinois.edu/), read by
  [illini-scheduler/data](https://github.com/illini-scheduler/data).
- GPAs, and Summer 2026's classes: [Wade Fagen-Ulmschneider's datasets](https://github.com/wadefagen/datasets), from
  grades the University released under the Freedom of Information Act and an Urbana Senate item. His repository has no
  licence, so ask him before reusing them in something of your own.
- Requirements: the [Academic Catalog](https://catalog.illinois.edu/) and
  [CITL](https://citl.illinois.edu/current-cutoff-scores).

## Running it

`python archive.py` updates the folders and `python -m unittest` checks them. Python 3.11 or newer, nothing to install.
The plan and its decisions are in [illini-scheduler/data#45](https://github.com/illini-scheduler/data/issues/45).

Something wrong, or something about you that should come down? Email illinischeduler@gmail.com.
