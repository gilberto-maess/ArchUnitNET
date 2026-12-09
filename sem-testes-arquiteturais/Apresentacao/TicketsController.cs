using Microsoft.AspNetCore.Mvc;
using Tickets.Aplicacao.Tickets.Services;
using Tickets.Dominio;
using Tickets.Infra;
namespace Tickets.Apresentacao;

[ApiController]
[Route("tickets")]
// Violação 3: o controller recebe e consulta um repositório diretamente.
public class TicketsController(TicketHandler handler, TicketRepository repository, TicketCounter counter) : ControllerBase
{
    [HttpPost]
    public Ticket Create(CreateTicketRequest request) => handler.Create(request.Title);

    [HttpGet]
    public IReadOnlyDictionary<Guid, string> List() => repository.GetAll();

    [HttpGet("count")]
    public IActionResult Count() => Ok(new { count = counter.Count() });

    [HttpGet("{id:guid}")]
    public IActionResult GetById(Guid id)
    {
        var title = repository.GetTitleById(id);
        if (title is null)
            return NotFound();

        return Ok(new { Id = id, Title = title });
    }
}

public record CreateTicketRequest(string Title);
