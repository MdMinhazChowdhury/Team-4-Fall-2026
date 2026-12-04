import tkinter as tk
from tkinter import ttk, messagebox

import sys
from pathlib import Path

# Add the project root to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from gui.sample_data import MOVIES, SHOWTIMES
from src.factories import BookingFactory


class MovieBookingApp:
    def __init__(self, root):
        self.root = root

        # Main window configuration
        self.root.title("Cinema Booking System")
        self.root.geometry("1100x700")
        self.root.minsize(900, 600)
        self.root.configure(bg="#121212")

        # Dark theme colors
        self.colors = {
            "background": "#121212",
            "sidebar": "#1C1C1C",
            "panel": "#242424",
            "accent": "#E50914",
            "text": "#FFFFFF",
            "secondary": "#AAAAAA",
        }

        self.movies = MOVIES
        self.showtimes = SHOWTIMES
        self.bookings = []
        self.next_booking_id = 1
        self.customer_id = 1
        self.create_styles()
        self.create_layout()
        self.show_home()

    def create_styles(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TButton",
            font=("Arial", 11),
            padding=10,
            background=self.colors["panel"],
            foreground=self.colors["text"],
        )

        style.map("TButton", background=[("active", self.colors["accent"])])

    def create_layout(self):

        # Main application container
        self.container = tk.Frame(self.root, bg=self.colors["background"])
        self.container.pack(fill="both", expand=True)

        # Sidebar navigation
        self.sidebar = tk.Frame(self.container, bg=self.colors["sidebar"], width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Application title
        tk.Label(
            self.sidebar,
            text="CINEMA",
            font=("Arial", 23, "bold"),
            fg=self.colors["accent"],
            bg=self.colors["sidebar"],
        ).pack(pady=(35, 5))

        tk.Label(
            self.sidebar,
            text="TICKET BOOKING",
            font=("Arial", 9),
            fg=self.colors["secondary"],
            bg=self.colors["sidebar"],
        ).pack(pady=(0, 35))

        # Navigation buttons
        self.create_nav_button("Home", self.show_home)
        self.create_nav_button("Movies", self.show_movies)
        self.create_nav_button("My Bookings", self.show_bookings)

        # Main content area container
        self.content_container = tk.Frame(self.container, bg=self.colors["background"])

        self.content_container.pack(
            side="right", fill="both", expand=True, padx=35, pady=30
        )

        # Scrollable canvas
        self.canvas = tk.Canvas(
            self.content_container, bg=self.colors["background"], highlightthickness=0
        )

        self.canvas.pack(side="left", fill="both", expand=True)

        # Vertical scrollbar
        self.scrollbar = ttk.Scrollbar(
            self.content_container, orient="vertical", command=self.canvas.yview
        )

        # Scrollbar will be displayed only when needed
        self.scrollbar_visible = False

        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        # Frame inside the canvas that holds all page content
        self.content = tk.Frame(self.canvas, bg=self.colors["background"])

        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.content, anchor="nw"
        )

        # Update scroll region and scrollbar visibility
        self.content.bind("<Configure>", self._update_scrollbar)

        # Make content width match the canvas
        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self.canvas_window, width=event.width
            ),
        )

        # Mouse wheel scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def create_nav_button(self, text, command):

        button = tk.Button(
            self.sidebar,
            text=text,
            font=("Arial", 12),
            fg=self.colors["text"],
            bg=self.colors["sidebar"],
            activebackground=self.colors["accent"],
            activeforeground=self.colors["text"],
            relief="flat",
            anchor="w",
            padx=25,
            pady=15,
            command=command,
            cursor="hand2",
        )

        button.pack(fill="x", padx=10, pady=3)

    def clear_content(self):

        for widget in self.content.winfo_children():
            widget.destroy()

    def _on_mousewheel(self, event):

        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _update_scrollbar(self, event=None):

        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        # Get the height of the content and visible canvas
        content_height = self.content.winfo_reqheight()
        canvas_height = self.canvas.winfo_height()

        # Show scrollbar only when content exceeds canvas height
        if content_height > canvas_height:
            if not self.scrollbar_visible:
                self.scrollbar.pack(side="right", fill="y")
                self.scrollbar_visible = True

        else:
            if self.scrollbar_visible:
                self.scrollbar.pack_forget()
                self.scrollbar_visible = False

            self.canvas.yview_moveto(0)


    def show_home(self):

        self.clear_content()

        # Welcome heading
        tk.Label(
            self.content,
            text="Welcome to Cinema",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"]
        ).pack(anchor="w", pady=(20, 10))

        tk.Label(
            self.content,
            text="Your movie ticket booking experience starts here.",
            font=("Arial", 12),
            fg=self.colors["secondary"],
            bg=self.colors["background"]
        ).pack(anchor="w", pady=(0, 30))

        # Accent line
        tk.Frame(
            self.content,
            bg=self.colors["accent"],
            height=3,
            width=100
        ).pack(anchor="w", pady=(0, 25))

        # Now Showing heading
        tk.Label(
            self.content,
            text="Now Showing",
            font=("Arial", 22, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"]
        ).pack(anchor="w", pady=(0, 5))

        tk.Label(
            self.content,
            text="Explore our currently available movies.",
            font=("Arial", 12),
            fg=self.colors["secondary"],
            bg=self.colors["background"]
        ).pack(anchor="w", pady=(0, 20))

        # Movie listings container
        movie_container = tk.Frame(
            self.content,
            bg=self.colors["background"]
        )
        movie_container.pack(fill="both", expand=True)

        # Display movies in two columns
        for index, movie in enumerate(self.movies):

            row = index // 2
            column = index % 2

            card = self.create_movie_card(
                movie_container,
                movie
            )

            card.grid(
                row=row,
                column=column,
                padx=10,
                pady=10,
                sticky="nsew"
            )

        movie_container.grid_columnconfigure(0, weight=1)
        movie_container.grid_columnconfigure(1, weight=1)


    def show_movies(self):

        self.clear_content()

        # Page heading
        tk.Label(
            self.content,
            text="Now Showing",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"]
        ).pack(anchor="w", pady=(10, 5))

        tk.Label(
            self.content,
            text="Explore our available movies.",
            font=("Arial", 12),
            fg=self.colors["secondary"],
            bg=self.colors["background"]
        ).pack(anchor="w", pady=(0, 25))

        # Container for movie cards
        movie_container = tk.Frame(
            self.content,
            bg=self.colors["background"]
        )
        movie_container.pack(fill="both", expand=True)

        # Display movies in two columns
        for index, movie in enumerate(self.movies):

            row = index // 2
            column = index % 2

            card = self.create_movie_card(
                movie_container,
                movie
            )

            card.grid(
                row=row,
                column=column,
                padx=10,
                pady=10,
                sticky="nsew"
            )

        movie_container.grid_columnconfigure(0, weight=1)
        movie_container.grid_columnconfigure(1, weight=1)

    def create_movie_card(self, parent, movie):

        card = tk.Frame(
            parent,
            bg=self.colors["panel"],
            padx=20,
            pady=20,
            highlightbackground="#383838",
            highlightthickness=1,
        )

        # Movie title
        tk.Label(
            card,
            text=movie.title,
            font=("Arial", 18, "bold"),
            fg=self.colors["text"],
            bg=self.colors["panel"],
        ).pack(anchor="w", pady=(0, 12))

        # Movie rating
        tk.Label(
            card,
            text=f"Rating: {movie.rating}",
            font=("Arial", 10, "bold"),
            fg=self.colors["accent"],
            bg=self.colors["panel"],
        ).pack(anchor="w", pady=3)

        # Movie runtime
        tk.Label(
            card,
            text=f"Runtime: {movie.runtime} minutes",
            font=("Arial", 10),
            fg=self.colors["secondary"],
            bg=self.colors["panel"],
        ).pack(anchor="w", pady=3)

        # Movie description
        tk.Label(
            card,
            text=movie.description,
            font=("Arial", 11),
            fg=self.colors["text"],
            bg=self.colors["panel"],
            wraplength=320,
            justify="left",
        ).pack(anchor="w", pady=(15, 10))

        # Movie information
        tk.Label(
            card,
            text=movie.get_movie_info(),
            font=("Arial", 9),
            fg=self.colors["secondary"],
            bg=self.colors["panel"],
        ).pack(anchor="w", pady=(5, 0))

        # View showtimes button
        tk.Button(
            card,
            text="View Showtimes",
            font=("Arial", 10, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            activebackground="#B20710",
            activeforeground=self.colors["text"],
            relief="flat",
            padx=15,
            pady=8,
            cursor="hand2",
            command=lambda selected_movie=movie: self.show_showtimes(selected_movie),
        ).pack(anchor="w", pady=(15, 0))
        return card

    def show_showtimes(self, movie):

        self.clear_content()

        # Back button
        tk.Button(
            self.content,
            text="< Back to Movies",
            font=("Arial", 10),
            fg=self.colors["text"],
            bg=self.colors["panel"],
            activebackground=self.colors["accent"],
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
            command=self.show_movies,
        ).pack(anchor="w", pady=(0, 20))

        # Movie heading
        tk.Label(
            self.content,
            text=movie.title,
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(0, 5))

        tk.Label(
            self.content,
            text="Select an available showtime.",
            font=("Arial", 12),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(0, 25))

        # Find showtimes belonging to the selected movie
        movie_showtimes = [
            showtime
            for showtime in SHOWTIMES
            if showtime.movie.movie_id == movie.movie_id
        ]

        # Display available showtimes
        for showtime in movie_showtimes:
            showtime_card = tk.Frame(
                self.content, bg=self.colors["panel"], padx=20, pady=15
            )

            showtime_card.pack(fill="x", pady=8)

            tk.Label(
                showtime_card,
                text=f"{showtime.date}  |  {showtime.time}",
                font=("Arial", 14, "bold"),
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w")

            tk.Label(
                showtime_card,
                text=f"Available seats: {showtime.get_availability()}",
                font=("Arial", 10),
                fg=self.colors["secondary"],
                bg=self.colors["panel"],
            ).pack(anchor="w", pady=(5, 0))

            tk.Button(
                showtime_card,
                text="Select Tickets",
                font=("Arial", 10, "bold"),
                fg=self.colors["text"],
                bg=self.colors["accent"],
                activebackground="#B20710",
                relief="flat",
                padx=15,
                pady=7,
                cursor="hand2",
                command=lambda selected_showtime=showtime: self.show_ticket_selection(
                    selected_showtime
                ),
            ).pack(anchor="w", pady=(12, 0))

        if not movie_showtimes:
            tk.Label(
                self.content,
                text="No showtimes are currently available.",
                font=("Arial", 12),
                fg=self.colors["secondary"],
                bg=self.colors["background"],
            ).pack(anchor="w")

    def show_ticket_selection(self, showtime):

        self.clear_content()

        # Back button
        tk.Button(
            self.content,
            text="< Back to Showtimes",
            font=("Arial", 10),
            fg=self.colors["text"],
            bg=self.colors["panel"],
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
            command=lambda: self.show_showtimes(showtime.movie),
        ).pack(anchor="w", pady=(0, 20))

        # Page heading
        tk.Label(
            self.content,
            text="Select Tickets",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(10, 10))

        # Selected movie and showtime
        tk.Label(
            self.content,
            text=f"Movie: {showtime.movie.title}",
            font=("Arial", 14, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=5)

        tk.Label(
            self.content,
            text=f"Date: {showtime.date}  |  Time: {showtime.time}",
            font=("Arial", 12),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=5)

        tk.Label(
            self.content,
            text=f"Available seats: {showtime.get_availability()}",
            font=("Arial", 12),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=5)

        # Ticket quantity
        tk.Label(
            self.content,
            text="Number of tickets:",
            font=("Arial", 12),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(25, 5))

        ticket_count = tk.StringVar(value="1")

        ticket_input = tk.Spinbox(
            self.content,
            from_=1,
            to=max(1, showtime.get_availability()),
            textvariable=ticket_count,
            font=("Arial", 12),
            width=8,
            state="readonly",
        )

        ticket_input.pack(anchor="w")

        # Display total price
        total_label = tk.Label(
            self.content,
            text="Total: $12.50",
            font=("Arial", 18, "bold"),
            fg=self.colors["accent"],
            bg=self.colors["background"],
        )

        total_label.pack(anchor="w", pady=20)

        def update_total(*args):
            try:
                quantity = int(ticket_count.get())
                total = quantity * 12.50

                total_label.config(text=f"Total: ${total:.2f}")
            except ValueError:
                total_label.config(text="Enter a valid quantity")

        ticket_count.trace_add("write", update_total)

        # Confirm booking button
        confirm_button = tk.Button(
            self.content,
            text="Confirm Booking",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            activebackground="#B20710",
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2",
            command=lambda: self.create_booking(showtime, ticket_count.get()),
        )

        confirm_button.pack(anchor="w")

        # Disable booking if no seats are available
        if showtime.get_availability() <= 0:
            ticket_input.config(state="disabled")
            confirm_button.config(state="disabled")
            total_label.config(text="No seats available")

    def create_booking(self, showtime, ticket_count):

        try:
            ticket_count = int(ticket_count)

            if ticket_count <= 0:
                raise ValueError("Please select at least one ticket.")

            booking = BookingFactory.create_booking(
                self.next_booking_id, self.customer_id, showtime, ticket_count
            )

            self.bookings.append(booking)
            self.next_booking_id += 1

            messagebox.showinfo(
                "Booking Confirmed",
                booking.get_confirmation() + f"\nTotal: ${booking.total_cost:.2f}",
            )

            self.show_bookings()

        except ValueError as error:
            messagebox.showerror("Booking Error", str(error))

    def show_bookings(self):

        self.clear_content()

        tk.Label(
            self.content,
            text="My Bookings",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=20)

        # Check whether the customer has any bookings
        if not self.bookings:
            tk.Label(
                self.content,
                text="You have no bookings yet.",
                font=("Arial", 12),
                fg=self.colors["secondary"],
                bg=self.colors["background"],
            ).pack(anchor="w")
            return

        # Display each booking
        for booking in self.bookings:
            booking_frame = tk.Frame(
                self.content, bg=self.colors["panel"], padx=20, pady=15
            )
            booking_frame.pack(fill="x", pady=10)

            tk.Label(
                booking_frame,
                text=booking.showtime.movie.title,
                font=("Arial", 18, "bold"),
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w")

            tk.Label(
                booking_frame,
                text=f"Booking ID: {booking.booking_id}",
                fg=self.colors["secondary"],
                bg=self.colors["panel"],
            ).pack(anchor="w")

            tk.Label(
                booking_frame,
                text=f"Date: {booking.showtime.date} | Time: {booking.showtime.time}",
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w", pady=5)

            tk.Label(
                booking_frame,
                text=f"Tickets: {booking.ticket_count}",
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w")

            tk.Label(
                booking_frame,
                text=f"Total: ${booking.total_cost:.2f} | Status: {booking.status}",
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w", pady=5)


if __name__ == "__main__":
    root = tk.Tk()

    app = MovieBookingApp(root)

    root.mainloop()
