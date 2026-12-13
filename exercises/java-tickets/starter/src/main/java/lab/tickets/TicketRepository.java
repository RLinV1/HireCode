package lab.tickets;
import java.util.List;
import org.springframework.stereotype.Repository;
@Repository
public class TicketRepository {
    private final List<Ticket> tickets = List.of(
        new Ticket(1, "Printer", TicketStatus.OPEN), new Ticket(2, "Monitor", TicketStatus.CLOSED),
        new Ticket(3, "Keyboard", TicketStatus.OPEN), new Ticket(4, "Mouse", TicketStatus.CLOSED),
        new Ticket(5, "Network", TicketStatus.OPEN));
    public TicketPage find(int page, int size) {
        int start = (int) Math.min((long) page * size, tickets.size());
        return new TicketPage(tickets.subList(start, Math.min(start + size, tickets.size())), tickets.size(), page, size);
    }
}
