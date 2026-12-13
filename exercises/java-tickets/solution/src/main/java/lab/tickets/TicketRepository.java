package lab.tickets;
import java.util.List;
import org.springframework.stereotype.Repository;
@Repository
public class TicketRepository {
    private final List<Ticket> tickets = List.of(
        new Ticket(1, "Printer", TicketStatus.OPEN), new Ticket(2, "Monitor", TicketStatus.CLOSED),
        new Ticket(3, "Keyboard", TicketStatus.OPEN), new Ticket(4, "Mouse", TicketStatus.CLOSED),
        new Ticket(5, "Network", TicketStatus.OPEN));
    public TicketPage find(int page, int size, TicketStatus status) {
        List<Ticket> matches = tickets.stream().filter(ticket -> status == null || ticket.status() == status).toList();
        int start = (int) Math.min((long) page * size, matches.size());
        return new TicketPage(matches.subList(start, Math.min(start + size, matches.size())), matches.size(), page, size);
    }
}
