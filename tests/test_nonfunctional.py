import unittest
import sys
import os
import time

sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/../src")

#(P:B) set models.py and factories.py

from models import Movie, Showtime
from factories import BookingFactory

#(P:B) Builds a showtime with as many seats as we need
def make_showtime(seats):
    return Showtime(1, Movie(1, "Inception", "A mind-bending thriller", "PG-13", 148), "2026-11-01", "7:00pm", seats)

#(P:B) testing performance of booking speed even with lots og booking
class TestPerformance(unittest.TestCase):

    def test_create_1000_bookings_under_one_second(self):
        #(P:B) make 1000 bookings and measure the time taken, aiming for less than 1 second
        showtime = make_showtime(1000)
        start = time.perf_counter()
        for i in range(1000):
            BookingFactory.create_booking(i, i, showtime, 1)
        elapsed = time.perf_counter() - start
        print(f"\n 1000 bookings created in {elapsed:.4f} seconds")
        self.assertLess(elapsed, 1.0)

    #(P:B) all 1000 bookings should be valid and unique and seats should be booked correctly
        self.assertEqual(showtime.get_availability(), 0)

    def test_create_10000_bookings_under_two_seconds(self):
        #(P:B) make 10000 bookings and measure the time taken, aiming for less than 2 seconds
        #using the same showtime to ensure that all bookings are valid and unique
        showtime = make_showtime(10000)
        start = time.perf_counter()
        for i in range(10000):
            BookingFactory.create_booking(i, i, showtime, 1)
        elapsed = time.perf_counter() - start
        print(f"\n 10000 bookings created in {elapsed:.4f} seconds")
        self.assertLess(elapsed, 2.0)
        self.assertEqual(showtime.get_availability(), 0)

    def test_create_100000_availability_checks_under_one_second(self):
        #(P:B) make 100000 availability checks and measure the time taken, aiming for less than 1 second
        showtime = make_showtime(1000)
        start = time.perf_counter()
        for i in range(100000):
            showtime.get_availability()
        elapsed = time.perf_counter() - start
        print(f"\n 100000 availability checks performed in {elapsed:.4f} seconds")
        self.assertLess(elapsed, 1.0)

        #(P:B) incorect input need to be refused but refusing  shouldn't change the seat count

class TestSecurityInputValidation(unittest.TestCase):

    def setUp(self):
        #(P:B) set up a showtime with 10 seats for testing
        self.showtime = make_showtime(10)

    def test_zero_tickets_rejected(self):
        #(P:B) test that booking zero tickets is rejected and creates an error
        with self.assertRaises(ValueError):
            BookingFactory.create_booking(1, 1, self.showtime, 0)
        self.assertEqual(self.showtime.get_availability(), 10)

    def test_non_integer_tickets_rejected(self):
        #(P:B) test that booking a non-integer number of tickets is rejected and creates an error
        for bad_input in (None, "2", 2.5, True, [2]):
            with self.subTest(ticket_count=bad_input):
                with self.assertRaises(TypeError):
                    BookingFactory.create_booking(1, 1, self.showtime, bad_input)
                self.assertEqual(self.showtime.get_availability(), 10)

    def test_huge_ticket_count_regected(self):
        #(P:B) asking for a huge number of tickets should be rejected and creates an error
        with self.assertRaises(ValueError):
            BookingFactory.create_booking(1, 1, self.showtime, 1000000)
        self.assertEqual(self.showtime.get_availability(), 10)

    def test_update_seats_cannot_be_negative(self):
        #(P:B) test that updating seats to a negative number is rejected and creates an error
        with self.assertRaises(ValueError):
            self.showtime.update_seats(-5)
        self.assertEqual(self.showtime.get_availability(), 10)

if __name__ == '__main__':
    unittest.main()
