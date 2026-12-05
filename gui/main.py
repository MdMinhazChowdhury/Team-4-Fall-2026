import tkinter as tk
from tkinter import ttk, messagebox

import sys
from pathlib import Path

# Add the project root to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.factories import BookingFactory, PricingFactory
from src.database import CinemaDatabase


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

        self.database = CinemaDatabase()
        self.database.initialize(seed=True)
        self.movies = self.database.get_movies()
        self.showtimes = self.database.get_showtimes()
        self.current_user = None
        self.next_booking_id = self.database.get_next_booking_id()
        self.create_styles()
        self.create_layout()
        self.show_login()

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
        self.create_nav_button("Account", self.show_account)
        self.create_nav_button("Administration", self.show_administration)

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

    def show_login(self):
        self.clear_content()

        tk.Label(
            self.content,
            text="Log In",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(10, 25))

        form = tk.Frame(self.content, bg=self.colors["panel"], padx=25, pady=25)
        form.pack(anchor="w", fill="x", pady=10)

        tk.Label(
            form,
            text="Username",
            font=("Arial", 11),
            fg=self.colors["text"],
            bg=self.colors["panel"],
        ).pack(anchor="w")
        username_entry = tk.Entry(form, font=("Arial", 12), width=30)
        username_entry.pack(anchor="w", pady=(5, 15))

        tk.Label(
            form,
            text="Password",
            font=("Arial", 11),
            fg=self.colors["text"],
            bg=self.colors["panel"],
        ).pack(anchor="w")
        password_entry = tk.Entry(form, font=("Arial", 12), width=30, show="*")
        password_entry.pack(anchor="w", pady=(5, 20))

        def login():
            try:
                user = self.database.authenticate_user(
                    username_entry.get(),
                    password_entry.get(),
                )
            except ValueError as error:
                messagebox.showerror("Login Error", str(error))
                return

            if user is None:
                messagebox.showerror(
                    "Login Error",
                    "Incorrect username or password.",
                )
                return

            self.current_user = user
            messagebox.showinfo(
                "Logged In",
                f"Welcome, {user['username']}!",
            )
            self.show_home()

        tk.Button(
            form,
            text="Log In",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            activebackground="#B20710",
            relief="flat",
            padx=18,
            pady=8,
            command=login,
        ).pack(anchor="w")

        tk.Button(
            self.content,
            text="Create an account",
            font=("Arial", 10),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
            relief="flat",
            cursor="hand2",
            command=self.show_register,
        ).pack(anchor="w", pady=(15, 0))

        tk.Button(
            self.content,
            text="Create an administrator account",
            font=("Arial", 10),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
            relief="flat",
            cursor="hand2",
            command=self.show_admin_register,
        ).pack(anchor="w", pady=(5, 0))

    def show_admin_register(self):
        self.clear_content()

        tk.Label(
            self.content,
            text="Administrator Setup",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(10, 10))
        tk.Label(
            self.content,
            text="A valid administrator setup password is required.",
            font=("Arial", 11),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(0, 15))

        form = tk.Frame(self.content, bg=self.colors["panel"], padx=25, pady=25)
        form.pack(anchor="w", fill="x", pady=10)

        tk.Label(
            form,
            text="Username",
            font=("Arial", 11),
            fg=self.colors["text"],
            bg=self.colors["panel"],
        ).pack(anchor="w")
        username_entry = tk.Entry(form, font=("Arial", 12), width=30)
        username_entry.pack(anchor="w", pady=(5, 15))

        tk.Label(
            form,
            text="Account password",
            font=("Arial", 11),
            fg=self.colors["text"],
            bg=self.colors["panel"],
        ).pack(anchor="w")
        password_entry = tk.Entry(form, font=("Arial", 12), width=30, show="*")
        password_entry.pack(anchor="w", pady=(5, 15))

        tk.Label(
            form,
            text="Administrator setup password",
            font=("Arial", 11),
            fg=self.colors["text"],
            bg=self.colors["panel"],
        ).pack(anchor="w")
        setup_password_entry = tk.Entry(
            form,
            font=("Arial", 12),
            width=30,
            show="*",
        )
        setup_password_entry.pack(anchor="w", pady=(5, 20))

        def register_administrator():
            try:
                user = self.database.create_user(
                    username_entry.get(),
                    password_entry.get(),
                    role="administrator",
                    admin_setup_password=setup_password_entry.get(),
                )
            except ValueError as error:
                messagebox.showerror("Administrator Setup", str(error))
                return

            self.current_user = user
            messagebox.showinfo(
                "Administrator Created",
                f"Welcome, {user['username']}!",
            )
            self.show_home()

        tk.Button(
            form,
            text="Create Administrator Account",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            activebackground="#B20710",
            relief="flat",
            padx=18,
            pady=8,
            command=register_administrator,
        ).pack(anchor="w")

        tk.Button(
            self.content,
            text="Back to Log In",
            font=("Arial", 10),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
            relief="flat",
            cursor="hand2",
            command=self.show_login,
        ).pack(anchor="w", pady=(15, 0))

    def show_register(self):
        self.clear_content()

        tk.Label(
            self.content,
            text="Create Account",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(10, 25))

        form = tk.Frame(self.content, bg=self.colors["panel"], padx=25, pady=25)
        form.pack(anchor="w", fill="x", pady=10)

        tk.Label(
            form,
            text="Username",
            font=("Arial", 11),
            fg=self.colors["text"],
            bg=self.colors["panel"],
        ).pack(anchor="w")
        username_entry = tk.Entry(form, font=("Arial", 12), width=30)
        username_entry.pack(anchor="w", pady=(5, 15))

        tk.Label(
            form,
            text="Password",
            font=("Arial", 11),
            fg=self.colors["text"],
            bg=self.colors["panel"],
        ).pack(anchor="w")
        password_entry = tk.Entry(form, font=("Arial", 12), width=30, show="*")
        password_entry.pack(anchor="w", pady=(5, 20))

        def register():
            try:
                user = self.database.create_user(
                    username_entry.get(),
                    password_entry.get(),
                )
            except ValueError as error:
                messagebox.showerror("Account Error", str(error))
                return

            self.current_user = user
            messagebox.showinfo(
                "Account Created",
                f"Welcome, {user['username']}!",
            )
            self.show_home()

        tk.Button(
            form,
            text="Create Account",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            activebackground="#B20710",
            relief="flat",
            padx=18,
            pady=8,
            command=register,
        ).pack(anchor="w")

        tk.Button(
            self.content,
            text="Already have an account? Log in",
            font=("Arial", 10),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
            relief="flat",
            cursor="hand2",
            command=self.show_login,
        ).pack(anchor="w", pady=(15, 0))

    def show_account(self):
        if self.current_user is None:
            self.show_login()
            return

        self.clear_content()
        tk.Label(
            self.content,
            text="Account",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(10, 20))

        tk.Label(
            self.content,
            text=f"Username: {self.current_user['username']}",
            font=("Arial", 13),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=5)

        tk.Label(
            self.content,
            text=f"Role: {self.current_user['role']}",
            font=("Arial", 11),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=5)

        tk.Button(
            self.content,
            text="Log Out",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            activebackground="#B20710",
            relief="flat",
            padx=18,
            pady=8,
            command=self.logout,
        ).pack(anchor="w", pady=(20, 0))

    def refresh_catalog(self):
        self.movies = self.database.get_movies()
        self.showtimes = self.database.get_showtimes()

    def require_administrator(self):
        return (
            self.current_user is not None
            and self.current_user["role"] == "administrator"
        )

    def show_administration(self):
        if not self.require_administrator():
            messagebox.showerror(
                "Access Denied",
                "Administrator access is required.",
            )
            self.show_account()
            return

        self.clear_content()
        self.refresh_catalog()

        tk.Label(
            self.content,
            text="Administration",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(10, 20))

        tk.Button(
            self.content,
            text="Add Movie",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            activebackground="#B20710",
            relief="flat",
            padx=18,
            pady=8,
            command=self.open_add_movie,
        ).pack(anchor="w", pady=(0, 15))

        tk.Label(
            self.content,
            text="Movies",
            font=("Arial", 18, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(5, 10))

        for movie in self.movies:
            card = tk.Frame(
                self.content,
                bg=self.colors["panel"],
                padx=15,
                pady=12,
            )
            card.pack(fill="x", pady=5)

            tk.Label(
                card,
                text=f"{movie.title} ({movie.rating}) - {movie.runtime} mins",
                font=("Arial", 12, "bold"),
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w")

            tk.Label(
                card,
                text=movie.description,
                font=("Arial", 10),
                fg=self.colors["secondary"],
                bg=self.colors["panel"],
                wraplength=700,
                justify="left",
            ).pack(anchor="w", pady=(5, 8))

            button_row = tk.Frame(card, bg=self.colors["panel"])
            button_row.pack(anchor="w")

            tk.Button(
                button_row,
                text="Edit",
                font=("Arial", 9),
                fg=self.colors["text"],
                bg=self.colors["accent"],
                relief="flat",
                padx=10,
                pady=5,
                command=lambda selected_movie=movie: self.open_edit_movie(
                    selected_movie
                ),
            ).pack(side="left", padx=(0, 8))

            tk.Button(
                button_row,
                text="Delete",
                font=("Arial", 9),
                fg=self.colors["text"],
                bg="#444444",
                relief="flat",
                padx=10,
                pady=5,
                command=lambda selected_movie=movie: self.delete_movie(
                    selected_movie
                ),
            ).pack(side="left")

        tk.Label(
            self.content,
            text="Showtimes",
            font=("Arial", 18, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(25, 10))

        tk.Button(
            self.content,
            text="Add Showtime",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            activebackground="#B20710",
            relief="flat",
            padx=18,
            pady=8,
            command=self.open_add_showtime,
        ).pack(anchor="w", pady=(0, 15))

        for showtime in self.showtimes:
            card = tk.Frame(
                self.content,
                bg=self.colors["panel"],
                padx=15,
                pady=12,
            )
            card.pack(fill="x", pady=5)

            tk.Label(
                card,
                text=(
                    f"{showtime.movie.title} - {showtime.date} "
                    f"{showtime.time} - {showtime.available_seats} seats"
                ),
                font=("Arial", 12, "bold"),
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w", pady=(0, 8))

            button_row = tk.Frame(card, bg=self.colors["panel"])
            button_row.pack(anchor="w")

            tk.Button(
                button_row,
                text="Edit",
                font=("Arial", 9),
                fg=self.colors["text"],
                bg=self.colors["accent"],
                relief="flat",
                padx=10,
                pady=5,
                command=lambda selected_showtime=showtime: self.open_edit_showtime(
                    selected_showtime
                ),
            ).pack(side="left", padx=(0, 8))

            tk.Button(
                button_row,
                text="Delete",
                font=("Arial", 9),
                fg=self.colors["text"],
                bg="#444444",
                relief="flat",
                padx=10,
                pady=5,
                command=lambda selected_showtime=showtime: self.delete_showtime(
                    selected_showtime
                ),
            ).pack(side="left")

        tk.Label(
            self.content,
            text="Accounts",
            font=("Arial", 18, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(25, 10))

        tk.Button(
            self.content,
            text="Create Account",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            activebackground="#B20710",
            relief="flat",
            padx=18,
            pady=8,
            command=self.open_create_account,
        ).pack(anchor="w", pady=(0, 15))

        for account in self.database.get_users(
            self.current_user["user_id"]
        ):
            card = tk.Frame(
                self.content,
                bg=self.colors["panel"],
                padx=15,
                pady=12,
            )
            card.pack(fill="x", pady=5)

            tk.Label(
                card,
                text=f"{account['username']} - {account['role']}",
                font=("Arial", 12, "bold"),
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(side="left")

            if account["user_id"] != self.current_user["user_id"]:
                tk.Button(
                    card,
                    text="Delete",
                    font=("Arial", 9),
                    fg=self.colors["text"],
                    bg="#444444",
                    relief="flat",
                    padx=10,
                    pady=5,
                    command=lambda selected_account=account: self.delete_account(
                        selected_account
                    ),
                ).pack(side="right")

        tk.Label(
            self.content,
            text="All Bookings",
            font=("Arial", 18, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(25, 10))

        all_bookings = self.database.get_all_bookings(
            self.current_user["user_id"]
        )
        if not all_bookings:
            tk.Label(
                self.content,
                text="There are no bookings yet.",
                font=("Arial", 11),
                fg=self.colors["secondary"],
                bg=self.colors["background"],
            ).pack(anchor="w")

        for booking in all_bookings:
            card = tk.Frame(
                self.content,
                bg=self.colors["panel"],
                padx=15,
                pady=12,
            )
            card.pack(fill="x", pady=5)

            username = booking["username"] or "Account deleted"
            tk.Label(
                card,
                text=(
                    f"Booking #{booking['booking_id']} - {username} - "
                    f"{booking['status']}"
                ),
                font=("Arial", 12, "bold"),
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w")

            tk.Label(
                card,
                text=(
                    f"{booking['movie_title']} | {booking['show_date']} "
                    f"at {booking['show_time']}"
                ),
                font=("Arial", 10),
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w", pady=(5, 0))

            tk.Label(
                card,
                text=(
                    f"Tickets: {booking['ticket_count']} | "
                    f"Type: {booking['ticket_type']} | "
                    f"Total: ${booking['total_cost']:.2f}"
                ),
                font=("Arial", 10),
                fg=self.colors["secondary"],
                bg=self.colors["panel"],
            ).pack(anchor="w", pady=(3, 0))
            if booking["seats"]:
                tk.Label(
                    card,
                    text=f"Seats: {', '.join(booking['seats'])}",
                    font=("Arial", 10),
                    fg=self.colors["secondary"],
                    bg=self.colors["panel"],
                ).pack(anchor="w", pady=(3, 0))

    def open_create_account(self):
        window = tk.Toplevel(self.root)
        window.title("Create Account")
        window.configure(bg=self.colors["background"])
        window.resizable(False, False)

        tk.Label(
            window,
            text="Username",
            font=("Arial", 10),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", padx=20, pady=(12, 3))
        username_entry = tk.Entry(window, width=40)
        username_entry.pack(padx=20)

        tk.Label(
            window,
            text="Password",
            font=("Arial", 10),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", padx=20, pady=(12, 3))
        password_entry = tk.Entry(window, width=40, show="*")
        password_entry.pack(padx=20)

        tk.Label(
            window,
            text="Role",
            font=("Arial", 10),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", padx=20, pady=(12, 3))
        role = tk.StringVar(value="customer")
        tk.OptionMenu(window, role, "customer", "administrator").pack(
            fill="x",
            padx=20,
        )

        tk.Label(
            window,
            text="Administrator setup password (required for admins)",
            font=("Arial", 10),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", padx=20, pady=(12, 3))
        setup_password_entry = tk.Entry(window, width=40, show="*")
        setup_password_entry.pack(padx=20)

        def create_account():
            try:
                self.database.create_managed_user(
                    self.current_user["user_id"],
                    username_entry.get(),
                    password_entry.get(),
                    role.get(),
                    admin_setup_password=setup_password_entry.get(),
                )
                window.destroy()
                self.show_administration()
                messagebox.showinfo(
                    "Account Created",
                    "The account was created successfully.",
                )
            except (ValueError, PermissionError) as error:
                messagebox.showerror(
                    "Account Error",
                    str(error),
                    parent=window,
                )

        tk.Button(
            window,
            text="Create Account",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            relief="flat",
            padx=18,
            pady=8,
            command=create_account,
        ).pack(pady=20)

    def delete_account(self, account):
        if not messagebox.askyesno(
            "Delete Account",
            f"Delete account '{account['username']}'?",
        ):
            return

        try:
            self.database.delete_user(
                self.current_user["user_id"],
                account["user_id"],
            )
            self.show_administration()
            messagebox.showinfo(
                "Account Deleted",
                f"Account '{account['username']}' was deleted.",
            )
        except (ValueError, PermissionError) as error:
            messagebox.showerror("Account Error", str(error))

    def open_add_movie(self):
        self._open_movie_editor(title="Add Movie")

    def open_edit_movie(self, movie):
        self._open_movie_editor(title="Edit Movie", movie=movie)

    def _open_movie_editor(self, title, movie=None):
        window = tk.Toplevel(self.root)
        window.title(title)
        window.configure(bg=self.colors["background"])
        window.resizable(False, False)

        fields = [
            ("Title", movie.title if movie else ""),
            ("Description", movie.description if movie else ""),
            ("Rating", movie.rating if movie else ""),
            ("Runtime", str(movie.runtime) if movie else ""),
        ]
        entries = {}

        for label_text, initial_value in fields:
            tk.Label(
                window,
                text=label_text,
                font=("Arial", 10),
                fg=self.colors["text"],
                bg=self.colors["background"],
            ).pack(anchor="w", padx=20, pady=(12, 3))

            entry = tk.Entry(window, width=50)
            entry.insert(0, initial_value)
            entry.pack(padx=20)
            entries[label_text] = entry

        def save():
            try:
                runtime = int(entries["Runtime"].get())
                if movie is None:
                    self.database.add_movie(
                        self.current_user["user_id"],
                        entries["Title"].get(),
                        entries["Description"].get(),
                        entries["Rating"].get(),
                        runtime,
                    )
                else:
                    self.database.update_movie(
                        self.current_user["user_id"],
                        movie.movie_id,
                        entries["Title"].get(),
                        entries["Description"].get(),
                        entries["Rating"].get(),
                        runtime,
                    )
                window.destroy()
                self.refresh_catalog()
                self.show_administration()
            except (ValueError, PermissionError) as error:
                messagebox.showerror("Movie Error", str(error), parent=window)

        tk.Button(
            window,
            text="Save",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            relief="flat",
            padx=18,
            pady=8,
            command=save,
        ).pack(pady=20)

    def delete_movie(self, movie):
        if not messagebox.askyesno(
            "Delete Movie",
            f"Delete '{movie.title}'?",
        ):
            return

        try:
            self.database.delete_movie(
                self.current_user["user_id"],
                movie.movie_id,
            )
            self.refresh_catalog()
            self.show_administration()
        except (ValueError, PermissionError) as error:
            messagebox.showerror("Delete Error", str(error))

    def open_add_showtime(self):
        self._open_showtime_editor(title="Add Showtime")

    def open_edit_showtime(self, showtime):
        self._open_showtime_editor(title="Edit Showtime", showtime=showtime)

    def _open_showtime_editor(self, title, showtime=None):
        if not self.movies:
            messagebox.showerror(
                "Showtime Error",
                "Add a movie before adding a showtime.",
            )
            return

        window = tk.Toplevel(self.root)
        window.title(title)
        window.configure(bg=self.colors["background"])
        window.resizable(False, False)

        tk.Label(
            window,
            text="Movie",
            font=("Arial", 10),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", padx=20, pady=(12, 3))

        movie_names = [movie.title for movie in self.movies]
        selected_movie_name = tk.StringVar(
            value=showtime.movie.title if showtime else movie_names[0]
        )
        tk.OptionMenu(window, selected_movie_name, *movie_names).pack(
            fill="x",
            padx=20,
        )

        fields = [
            ("Date", showtime.date if showtime else ""),
            ("Time", showtime.time if showtime else ""),
            (
                "Available seats",
                str(showtime.available_seats) if showtime else "",
            ),
        ]
        entries = {}

        for label_text, initial_value in fields:
            tk.Label(
                window,
                text=label_text,
                font=("Arial", 10),
                fg=self.colors["text"],
                bg=self.colors["background"],
            ).pack(anchor="w", padx=20, pady=(12, 3))

            entry = tk.Entry(window, width=40)
            entry.insert(0, initial_value)
            entry.pack(padx=20)
            entries[label_text] = entry

        def save():
            try:
                selected_movie = next(
                    movie
                    for movie in self.movies
                    if movie.title == selected_movie_name.get()
                )
                available_seats = int(entries["Available seats"].get())

                if showtime is None:
                    self.database.add_showtime(
                        self.current_user["user_id"],
                        selected_movie.movie_id,
                        entries["Date"].get(),
                        entries["Time"].get(),
                        available_seats,
                    )
                else:
                    self.database.update_showtime(
                        self.current_user["user_id"],
                        showtime.showtime_id,
                        selected_movie.movie_id,
                        entries["Date"].get(),
                        entries["Time"].get(),
                        available_seats,
                    )

                window.destroy()
                self.refresh_catalog()
                self.show_administration()
            except (ValueError, PermissionError) as error:
                messagebox.showerror("Showtime Error", str(error), parent=window)

        tk.Button(
            window,
            text="Save",
            font=("Arial", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["accent"],
            relief="flat",
            padx=18,
            pady=8,
            command=save,
        ).pack(pady=20)

    def delete_showtime(self, showtime):
        if not messagebox.askyesno(
            "Delete Showtime",
            f"Delete {showtime.movie.title} at {showtime.time}?",
        ):
            return

        try:
            self.database.delete_showtime(
                self.current_user["user_id"],
                showtime.showtime_id,
            )
            self.refresh_catalog()
            self.show_administration()
        except (ValueError, PermissionError) as error:
            messagebox.showerror("Delete Error", str(error))

    def logout(self):
        self.current_user = None
        messagebox.showinfo("Logged Out", "You have been logged out.")
        self.show_login()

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
            for showtime in self.showtimes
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

        tk.Label(
            self.content,
            text="Ticket type:",
            font=("Arial", 12),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(15, 5))

        pricing = PricingFactory.get_pricing()
        ticket_type = tk.StringVar(value="adult")
        ticket_type_input = ttk.Combobox(
            self.content,
            textvariable=ticket_type,
            values=list(pricing),
            state="readonly",
            width=12,
        )
        ticket_type_input.pack(anchor="w")

        tk.Label(
            self.content,
            text="Choose seats (or leave unselected for automatic assignment):",
            font=("Arial", 12),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=(15, 5))

        selected_seats = []
        seat_buttons = {}
        seat_map = tk.Frame(self.content, bg=self.colors["background"])
        seat_map.pack(anchor="w")
        seat_legend = tk.Frame(self.content, bg=self.colors["background"])
        seat_legend.pack(anchor="w", pady=(5, 0))
        for label, color in (
            ("Available", self.colors["panel"]),
            ("Selected", self.colors["accent"]),
            ("Taken", "#555555"),
        ):
            tk.Label(
                seat_legend,
                text="  ",
                bg=color,
            ).pack(side="left", padx=(0, 4))
            tk.Label(
                seat_legend,
                text=label,
                fg=self.colors["secondary"],
                bg=self.colors["background"],
            ).pack(side="left", padx=(0, 12))

        selected_seat_label = tk.Label(
            self.content,
            text="Seats will be assigned automatically.",
            font=("Arial", 10),
            fg=self.colors["secondary"],
            bg=self.colors["background"],
        )
        selected_seat_label.pack(anchor="w", pady=(8, 0))

        def refresh_seat_buttons():
            selected = set(selected_seats)
            for label, button in seat_buttons.items():
                if showtime.is_seat_taken(label):
                    button.config(
                        state="disabled",
                        bg="#555555",
                        fg=self.colors["secondary"],
                        disabledforeground=self.colors["secondary"],
                        cursor="arrow",
                    )
                elif label in selected:
                    button.config(
                        state="normal",
                        bg=self.colors["accent"],
                        fg=self.colors["text"],
                        cursor="hand2",
                    )
                elif len(selected) >= int(ticket_count.get()):
                    button.config(
                        state="disabled",
                        bg=self.colors["panel"],
                        fg=self.colors["secondary"],
                        disabledforeground=self.colors["secondary"],
                        cursor="arrow",
                    )
                else:
                    button.config(
                        state="normal",
                        bg=self.colors["panel"],
                        fg=self.colors["text"],
                        cursor="hand2",
                    )

        def update_seat_status():
            count = int(ticket_count.get())
            refresh_seat_buttons()
            if selected_seats:
                selected_seat_label.config(
                    text=(
                        f"Selected {len(selected_seats)} of {count}: "
                        f"{', '.join(selected_seats)}"
                    )
                )
                can_confirm = len(selected_seats) == count
            else:
                selected_seat_label.config(
                    text="Seats will be assigned automatically."
                )
                can_confirm = True

            if showtime.get_availability() == 0:
                can_confirm = False
            confirm_button.config(
                state="normal" if can_confirm else "disabled"
            )

        def toggle_seat(label):
            if label in selected_seats:
                selected_seats.remove(label)
            elif len(selected_seats) < int(ticket_count.get()):
                selected_seats.append(label)
            update_seat_status()

        def clear_selected_seats():
            selected_seats.clear()
            update_seat_status()

        for seat_row in showtime.get_seat_map():
            row_frame = tk.Frame(seat_map, bg=self.colors["background"])
            row_frame.pack(anchor="w", pady=2)
            row_name = seat_row[0]["seat"].rstrip("0123456789")
            tk.Label(
                row_frame,
                text=row_name,
                width=3,
                fg=self.colors["secondary"],
                bg=self.colors["background"],
            ).pack(side="left")
            for seat in seat_row:
                label = seat["seat"]
                button = tk.Button(
                    row_frame,
                    text=label,
                    width=5,
                    padx=2,
                    pady=4,
                    relief="flat",
                    disabledforeground=self.colors["secondary"],
                    command=lambda seat_label=label: toggle_seat(seat_label),
                )
                button.pack(side="left", padx=2)
                seat_buttons[label] = button

        tk.Button(
            self.content,
            text="Auto-assign seats",
            font=("Arial", 9),
            fg=self.colors["text"],
            bg=self.colors["panel"],
            activebackground=self.colors["accent"],
            relief="flat",
            padx=10,
            pady=5,
            cursor="hand2",
            command=clear_selected_seats,
        ).pack(anchor="w", pady=(8, 0))

        refresh_seat_buttons()

        total_label = tk.Label(
            self.content,
            text=f"Total: ${PricingFactory.get_price(ticket_type.get()):.2f}",
            font=("Arial", 18, "bold"),
            fg=self.colors["accent"],
            bg=self.colors["background"],
        )

        total_label.pack(anchor="w", pady=20)

        def update_total(*args):
            try:
                quantity = int(ticket_count.get())
                total = quantity * PricingFactory.get_price(ticket_type.get())

                total_label.config(text=f"Total: ${total:.2f}")
            except ValueError:
                total_label.config(text="Enter a valid quantity")

        ticket_count.trace_add("write", update_total)
        ticket_type.trace_add("write", update_total)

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
            command=lambda: self.create_booking(
                showtime,
                ticket_count.get(),
                ticket_type.get(),
                selected_seats.copy() or None,
            ),
        )

        confirm_button.pack(anchor="w")

        # Disable booking if no seats are available
        if showtime.get_availability() <= 0:
            ticket_input.config(state="disabled")
            confirm_button.config(state="disabled")
            total_label.config(text="No seats available")
        else:
            ticket_count.trace_add("write", update_seat_status)
            update_seat_status()

    def create_booking(
        self,
        showtime,
        ticket_count,
        ticket_type="adult",
        seats=None,
    ):

        try:
            if self.current_user is None:
                messagebox.showerror(
                    "Booking Error",
                    "Please log in before booking tickets.",
                )
                self.show_login()
                return

            ticket_count = int(ticket_count)

            if ticket_count <= 0:
                raise ValueError("Please select at least one ticket.")

            booking = BookingFactory.create_booking(
                self.next_booking_id,
                self.current_user["user_id"],
                showtime,
                ticket_count,
                ticket_type=ticket_type,
                seats=seats,
            )

            try:
                self.database.save_booking(
                    booking,
                    user_id=self.current_user["user_id"],
                )
            except Exception:
                if booking.seats:
                    showtime.release_seats(booking.seats)
                raise

            self.next_booking_id += 1

            messagebox.showinfo(
                "Booking Confirmed",
                booking.get_confirmation() + f"\nTotal: ${booking.total_cost:.2f}",
            )

            self.show_bookings()

        except (TypeError, ValueError) as error:
            messagebox.showerror("Booking Error", str(error))

    def show_bookings(self):

        self.clear_content()

        if self.current_user is None:
            tk.Label(
                self.content,
                text="My Bookings",
                font=("Arial", 28, "bold"),
                fg=self.colors["text"],
                bg=self.colors["background"],
            ).pack(anchor="w", pady=20)
            tk.Label(
                self.content,
                text="Log in to view your bookings.",
                font=("Arial", 12),
                fg=self.colors["secondary"],
                bg=self.colors["background"],
            ).pack(anchor="w")
            tk.Button(
                self.content,
                text="Log In",
                font=("Arial", 11, "bold"),
                fg=self.colors["text"],
                bg=self.colors["accent"],
                activebackground="#B20710",
                relief="flat",
                padx=18,
                pady=8,
                command=self.show_login,
            ).pack(anchor="w", pady=(15, 0))
            return

        tk.Label(
            self.content,
            text="My Bookings",
            font=("Arial", 28, "bold"),
            fg=self.colors["text"],
            bg=self.colors["background"],
        ).pack(anchor="w", pady=20)

        bookings = self.database.get_user_bookings(
            self.current_user["user_id"]
        )

        # Check whether the customer has any bookings
        if not bookings:
            tk.Label(
                self.content,
                text="You have no bookings yet.",
                font=("Arial", 12),
                fg=self.colors["secondary"],
                bg=self.colors["background"],
            ).pack(anchor="w")
            return

        # Display each booking
        for booking in bookings:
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
                text=(
                    f"Tickets: {booking.ticket_count} "
                    f"({booking.ticket_type})"
                ),
                fg=self.colors["text"],
                bg=self.colors["panel"],
            ).pack(anchor="w")

            if booking.seats:
                tk.Label(
                    booking_frame,
                    text=f"Seats: {', '.join(booking.seats)}",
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
