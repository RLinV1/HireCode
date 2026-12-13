package lab.tickets;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
@org.springframework.test.context.TestExecutionListeners(listeners = org.springframework.test.context.support.DependencyInjectionTestExecutionListener.class)
@SpringBootTest @AutoConfigureMockMvc
class TicketFilterTest {
    @Autowired MockMvc mvc;
    @Test void filterPrecedesPaginationAndTotal() throws Exception {
        mvc.perform(get("/tickets?status=OPEN&size=2")).andExpect(status().isOk())
            .andExpect(jsonPath("$.total").value(3)).andExpect(jsonPath("$.items.length()").value(2))
            .andExpect(jsonPath("$.items[0].id").value(1)).andExpect(jsonPath("$.items[1].id").value(3));
        mvc.perform(get("/tickets?status=OPEN&size=2&page=1")).andExpect(status().isOk())
            .andExpect(jsonPath("$.total").value(3)).andExpect(jsonPath("$.items[0].id").value(5));
        mvc.perform(get("/tickets?status=CLOSED")).andExpect(status().isOk())
            .andExpect(jsonPath("$.total").value(2)).andExpect(jsonPath("$.items[0].id").value(2));
    }
    @Test void invalidStatusUsesApiConvention() throws Exception {
        for (String value : new String[]{"UNKNOWN", "", "open"})
            mvc.perform(get("/tickets").param("status", value)).andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error").value("invalid_request"));
    }
}
