1. Rooms are identified by `room_code`, teams by `team_name`. A booking takes one full hour; days are 'MON', 'TUE' and 'WED' and hours run from 8 to 17. If the room or the team does not exist, nothing may change.
2. A room can be booked only once per day and hour.
3. Booking: a team books a room for a day and hour only if the room is free then, the number of attendees is positive and at most the room's `seats`, and the team holds fewer than `max_per_day` bookings on that day. Otherwise nothing may change.
4. Earliest free hour: when the request asks for the earliest free hour of a room on a day, the lowest free hour from 8 to 17 is booked under the same conditions.
5. Moving: a team moves one of its bookings to another hour of the same room and day only if the new hour is free; the booking keeps its `booking_id`. Otherwise nothing may change.
6. Cancelling: a team cancels one of its bookings by deleting it. A team cannot cancel or move another team's booking.
7. Rows of `rooms` and `teams` never change.
