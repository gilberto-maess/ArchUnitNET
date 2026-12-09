using Tickets.Dominio;
using Tickets.Infra;
using Tickets.Aplicacao.Notifications.Services;
namespace Tickets.Aplicacao.Tickets.Services;

// Violação 1: uma classe no namespace de serviços deveria terminar com Service.
public class TicketHandler(TicketRepository repository, NotificationService notifications)
{
    public Ticket Create(string title)
    {
        var ticket = new Ticket(title);
        repository.Save(ticket.Id, ticket.Title);
        // Violação 4: Tickets acessa Notifications diretamente, contra a regra de isolamento entre módulos.
        notifications.Notify(ticket.Title);
        return ticket;
    }
}
