package lab.members;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@RestController
class MemberController {
    private final MemberRepository repository;

    MemberController(MemberRepository repository) {
        this.repository = repository;
    }

    @GetMapping("/teams/{team}/members")
    List<Member> members(@PathVariable String team) {
        return repository.findByTeam(team);
    }
}
