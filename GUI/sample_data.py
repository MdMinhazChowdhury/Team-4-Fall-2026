
from src.models import Movie, Showtime


# Temporary movie records for GUI development.
# These will eventually come from the backend/database.

MOVIES = [
    Movie(
        1,
        "Inception",
        "A skilled thief enters people's dreams to steal "
        "secrets and attempts an impossible mission.",
        "PG-13",
        148
    ),

    Movie(
        2,
        "Interstellar",
        "A team of explorers travels beyond this galaxy "
        "to discover whether mankind has a future among the stars.",
        "PG-13",
        169
    ),

    Movie(
        3,
        "The Dark Knight",
        "Batman faces his greatest challenge when Gotham "
        "City is threatened by the Joker.",
        "PG-13",
        152
    ),

    Movie(
        4,
        "The Matrix",
        "A computer hacker discovers the truth about "
        "the world he lives in.",
        "R",
        136
    )
]

# Temporary showtime records for GUI development.
# Each showtime is connected to an existing Movie object.

SHOWTIMES = [
    # Inception
    Showtime(1, MOVIES[0], "2026-12-03", "12:00 PM", 50),
    Showtime(2, MOVIES[0], "2026-12-03", "3:30 PM", 45),
    Showtime(3, MOVIES[0], "2026-12-03", "7:00 PM", 40),

    # Interstellar
    Showtime(4, MOVIES[1], "2026-12-03", "1:00 PM", 50),
    Showtime(5, MOVIES[1], "2026-12-03", "6:00 PM", 35),

    # The Dark Knight
    Showtime(6, MOVIES[2], "2026-12-03", "2:00 PM", 45),
    Showtime(7, MOVIES[2], "2026-12-03", "8:00 PM", 40),

    # The Matrix
    Showtime(8, MOVIES[3], "2026-12-03", "4:00 PM", 50),
    Showtime(9, MOVIES[3], "2026-12-03", "9:00 PM", 30),
]
