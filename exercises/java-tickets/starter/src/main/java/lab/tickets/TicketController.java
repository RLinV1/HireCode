package lab.tickets;
import org.springframework.web.bind.annotation.*;
@RestController
public class TicketController {
    private final TicketRepository repository;
    public TicketController(TicketRepository repository) { this.repository = repository; }
    @GetMapping("/tickets")
    public TicketPage list(@RequestParam(defaultValue="0") int page, @RequestParam(defaultValue="2") int size) {
        if (page < 0 || size < 1 || size > 100) throw new IllegalArgumentException();
        return repository.find(page, size);
    }
}
