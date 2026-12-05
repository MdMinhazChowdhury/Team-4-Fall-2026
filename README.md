# Movie Ticket Booking System

A desktop cinema ticket-booking application built with Python and Tkinter. It supports customer and administrator accounts, movie and showtime management, ticket pricing, and seat selection.

## Requirements

- Python 3.9 or later
- Tkinter (included with most Python installations)

The project uses Python's standard library and does not require additional Python packages.

## Setup

Download the repository and open in VSCode or other complier python compatible.

Run these commands from the repository root (the folder containing `gui`, `src`, and `tests`).

### Admin setup

To create an administrator account, set `CINEMA_ADMIN_SETUP_PASSWORD` before starting the application, then enter that same value in the administrator setup form.

The admin password is needed to create the first admin account, go into terminal and insert this snippet:

PowerShell:

```powershell
$env:CINEMA_ADMIN_SETUP_PASSWORD = "choose-a-setup-password"
python gui\main.py
```

Replace "choose-a-setup-password" with a strong password.

## Run the application

From the repository root, with the virtual environment activated:

```sh
python gui/main.py
```

On Windows, `python gui\main.py` can also be used. The application initializes its SQLite database (`cinema.db`) in the repository root on first launch.
