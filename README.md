# Python & Algorithm Contest System

A local contest system similar to Quera, built with FastAPI, Jinja2, and SQLite.

## Features
- Student login with username and password
- 7 problems from easy to medium with different point values
- Server-side judging with multiple test cases and partial scoring
- Submissions section with per-test-case details in Persian
- Scoreboard with hiding during the last 15 minutes
- Admin panel for managing problems, samples, and tests

## Installation and Running

```bash
cd contest
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
python seed.py
uvicorn app.main:app --reload
```

Then open: http://127.0.0.1:8000

## Sample Accounts
| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Student | `student1` | `pass123` |
| Student | `student2` | `pass123` |
| Student | `student3` | `pass123` |

## Scoring Rules
- Each passed test case awards an equal share of the problem's points
- Only the **best submission** per problem counts toward the total score
- There is no time penalty

## Contest Timing
- Default duration: 90 minutes
- The contest does not start when the service boots; the admin must press the **Start Contest** button on `/admin`
- The admin can **pause** or **reset** the timer
- Every time the service is stopped and restarted, the timer resets to "waiting to start"
- The scoreboard is hidden from students during the last 15 minutes
- Running `python seed.py` again rebuilds the database from scratch

## Screenshots
<table>
  <tr>
    <td><img src="./images/Screenshot1.png" alt="Screenshot1" width="400"></td>
    <td><img src="./images/Screenshot2.png" alt="Screenshot2" width="400"></td>
  </tr>
</table>