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
class TicketApiTest {
    @Autowired MockMvc mvc;
    @Test void defaultOrderAndTotal() throws Exception {
        mvc.perform(get("/tickets")).andExpect(status().isOk()).andExpect(jsonPath("$.total").value(5))
            .andExpect(jsonPath("$.items[0].id").value(1)).andExpect(jsonPath("$.items[1].id").value(2));
    }
    @Test void laterAndEmptyPages() throws Exception {
        mvc.perform(get("/tickets?page=2")).andExpect(status().isOk()).andExpect(jsonPath("$.items[0].id").value(5));
        mvc.perform(get("/tickets?page=99")).andExpect(status().isOk()).andExpect(jsonPath("$.items.length()").value(0));
    }
    @Test void invalidPaginationUsesApiConvention() throws Exception {
        for (String query : new String[]{"page=-1", "size=0", "size=101", "page=oops"})
            mvc.perform(get("/tickets?" + query)).andExpect(status().isBadRequest()).andExpect(jsonPath("$.error").value("invalid_request"));
    }
}
