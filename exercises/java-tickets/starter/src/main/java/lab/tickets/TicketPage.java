package lab.tickets;
import java.util.List;
public record TicketPage(List<Ticket> items, long total, int page, int size) {}
