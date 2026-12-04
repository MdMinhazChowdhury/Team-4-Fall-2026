# src/factories.py
from models import Booking, Showtime

class BookingFactory:
    @staticmethod
    #(P:B) added ticket_type (FR7) and seats (FR5), the old 4 values still work and give an adult ticket with seats picked automatically
    def create_booking(booking_id: int, customer_id: int, showtime: Showtime, ticket_count: int, ticket_type: str = "adult", seats=None) -> Booking:
        """
        Factory method to instantiate a Booking object after verifying seat availability.
        """
        #(P:B) any non whole, zero, and/or negative numbers should be rejected
        if isinstance(ticket_count, bool) or not isinstance(ticket_count,int):
            raise TypeError("Ticket count must be a whole number.")
        if ticket_count < 1:
            raise ValueError("Ticket count must be a positive integer.")

        #(P:B) added: an onknown ticket type should be rejected before any seats are taken
        ticket_type = PricingFactory.normalize_type(ticket_type)

        
        if showtime.get_availability() < ticket_count:
            raise ValueError("Not enough available seats for this showtime.")
        
        # Deduct seats upon successful creation
        showtime.update_seats(ticket_count)
        
        # Return the newly instantiated Booking object
        return Booking(booking_id, customer_id, showtime, ticket_count)