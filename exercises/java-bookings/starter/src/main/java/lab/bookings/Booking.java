package lab.bookings;

import java.time.LocalTime;

record Booking(String room, LocalTime start, LocalTime end) {
    boolean overlaps(LocalTime requestedStart, LocalTime requestedEnd) {
        return !requestedStart.isAfter(end) && !start.isAfter(requestedEnd);
    }
}
