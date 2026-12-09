using Tickets.Infra;

namespace Tickets.Aplicacao.Tickets.Services;

public class TicketCounter(TicketRepository repository)
{
    public int Count() => repository.Count();
}
